import streamlit as st
from pypdf import PdfReader, PdfWriter
from pdf2image import convert_from_bytes
import io

# ページ設定
st.set_page_config(page_title="PDF結合ツール", layout="wide")

# カスタムCSS（ボタンを少し見やすくするため）
st.markdown("""
<style>
    div.stButton > button {
        width: 100%;
        padding: 0px 5px;
    }
</style>
""", unsafe_allow_html=True)

st.title("📄 PDF結合・編集ツール")
st.markdown("PDFをアップロードし、ボタンで順番を入れ替えて結合できます。")

# --- セッションステートの初期化 ---
# 画面がリロードされても変数を保持するための「金庫」みたいなものです
if "page_order" not in st.session_state:
    st.session_state.page_order = []  # 現在の並び順（IDのリスト）
if "pdf_data_cache" not in st.session_state:
    st.session_state.pdf_data_cache = [] # 読み込んだPDFデータ

# --- サイドバー：ファイルアップロード ---
st.sidebar.header("1. ファイルを選択")
uploaded_files = st.sidebar.file_uploader(
    "PDFファイルをここにドロップ", 
    type="pdf", 
    accept_multiple_files=True
)

# --- 処理関数（ボタンが押されたときに動く処理） ---
def move_left(index):
    """指定したインデックスのページを左（前）へ移動"""
    if index > 0:
        lst = st.session_state.page_order
        lst[index], lst[index-1] = lst[index-1], lst[index]

def move_right(index):
    """指定したインデックスのページを右（後）へ移動"""
    lst = st.session_state.page_order
    if index < len(lst) - 1:
        lst[index], lst[index+1] = lst[index+1], lst[index]

def delete_page(index):
    """指定したインデックスのページを削除"""
    st.session_state.page_order.pop(index)

# --- メイン処理 ---
if uploaded_files:
    # ファイルが変更されたかチェック（簡易的な判定）
    current_file_names = [f.name for f in uploaded_files]
    cached_file_names = [d["file_name"] for d in st.session_state.pdf_data_cache]
    
    # 新しいファイルがアップロードされた場合のみ、重い読み込み処理を行う
    if set(current_file_names) != set(cached_file_names):
        all_pages = []
        progress_text = "PDFを読み込んでいます..."
        my_bar = st.progress(0, text=progress_text)
        
        try:
            total_files = len(uploaded_files)
            for file_idx, uploaded_file in enumerate(uploaded_files):
                bytes_data = uploaded_file.getvalue()
                reader = PdfReader(io.BytesIO(bytes_data))
                images = convert_from_bytes(bytes_data)

                for page_idx, page in enumerate(reader.pages):
                    all_pages.append({
                        "id": len(all_pages), 
                        "file_name": uploaded_file.name,
                        "page_no": page_idx + 1,
                        "page_obj": page,
                        "image": images[page_idx]
                    })
                my_bar.progress((file_idx + 1) / total_files, text=progress_text)
            
            my_bar.empty()
            
            # データをキャッシュに保存
            st.session_state.pdf_data_cache = all_pages
            # 初期の並び順をセット（0, 1, 2...）
            st.session_state.page_order = list(range(len(all_pages)))
            
        except Exception as e:
            st.error(f"エラーが発生しました: {e}")
            st.stop()

    # --- 画面表示 ---
    st.header("2. ページの並べ替え")
    
    # 現在のページ数
    current_order = st.session_state.page_order
    all_pages = st.session_state.pdf_data_cache
    
    if not current_order:
        st.warning("ページがすべて削除されました。リロードしてやり直してください。")
    else:
        # グリッド表示（4列）
        cols = st.columns(4)
        
        for i, page_id in enumerate(current_order):
            # page_id を使って元のデータから情報を引っ張ってくる
            page_data = all_pages[page_id]
            
            with cols[i % 4]:
                # カードのような見た目にするためのコンテナ
                with st.container(border=True):
                    # 画像
                    st.image(page_data["image"], use_container_width=True)
                    st.caption(f"{page_data['file_name']} (p.{page_data['page_no']})")
                    
                    # 操作ボタン（3つ横並び）
                    b_col1, b_col2, b_col3 = st.columns([1, 1, 1])
                    
                    with b_col1:
                        # 左へ移動ボタン
                        # 先頭のときは無効化(disabled)
                        st.button("◀", key=f"left_{i}", on_click=move_left, args=(i,), disabled=(i==0))
                    
                    with b_col2:
                         # 右へ移動ボタン
                         # 末尾のときは無効化
                        st.button("▶", key=f"right_{i}", on_click=move_right, args=(i,), disabled=(i==len(current_order)-1))
                    
                    with b_col3:
                        # 削除ボタン
                        st.button("🗑️", key=f"del_{i}", on_click=delete_page, args=(i,), type="primary")

    # --- 保存ボタン ---
    st.divider()
    st.header("3. 保存")
    
    if st.button("現在の並び順でPDFを作成", type="primary", use_container_width=True):
        if not current_order:
             st.warning("ページがありません")
        else:
            try:
                writer = PdfWriter()
                for page_id in current_order:
                    writer.add_page(all_pages[page_id]["page_obj"])

                output_pdf = io.BytesIO()
                writer.write(output_pdf)
                output_pdf.seek(0)

                st.success("作成完了！")
                st.download_button(
                    label="PDFをダウンロード",
                    data=output_pdf,
                    file_name="merged_output.pdf",
                    mime="application/pdf"
                )
            except Exception as e:
                st.error(f"作成エラー: {e}")

else:
    st.info("左側のサイドバーからPDFファイルをアップロードしてください。")