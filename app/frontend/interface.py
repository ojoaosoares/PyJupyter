import streamlit as st
import os
from websocket import create_connection
from streamlit_monaco import st_monaco

STORAGE_PATH = "user_storage"
if not os.path.exists(STORAGE_PATH):
    os.makedirs(STORAGE_PATH)

st.set_page_config(
    page_title="AsyncPy Shell IDE",
    page_icon="⚡",
    layout="wide"
)

st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
        background-color: #ff4b4b;
        color: white;
        font-weight: bold;
    }
    .sidebar .stButton>button {
        height: 2em;
        background-color: #262730;
    }
    </style>
    """, unsafe_allow_html=True)

st.sidebar.title("📁 Workspace Explorer")
st.sidebar.caption("Files uploaded here will be available in /workspace")

uploaded_files = st.sidebar.file_uploader(
    "Upload data (CSV, TXT, etc.)", 
    accept_multiple_files=True
)

if uploaded_files:
    for uploaded_file in uploaded_files:
        file_path = os.path.join(STORAGE_PATH, uploaded_file.name)
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
    st.sidebar.success(f"{len(uploaded_files)} file(s) ready!")

files = os.listdir(STORAGE_PATH)
if files:
    st.sidebar.markdown("---")
    st.sidebar.subheader("Files in /workspace:")
    for f in files:
        st.sidebar.code(f, language="bash")
    
    if st.sidebar.button("🗑️ Clear Workspace"):
        for f in files:
            os.remove(os.path.join(STORAGE_PATH, f))
        st.rerun()

st.title("⚡ AsyncPy-Shell Professional IDE")
st.caption("Jupyter-like environment with Persistent Workspace")

col1, col2 = st.columns([0.6, 0.4])

with col1:
    st.subheader("Code Editor")
    default_code = """import os

# Check files in workspace
files = os.listdir('.')
print(f"Files found: {files}")

# Example: Read a file if it exists
# with open('data.txt', 'r') as f:
#     print(f.read())
"""
    content = st_monaco(
        value=default_code,
        height="400px",
        language="python",
        theme="vs-dark",
    )

    execute_btn = st.button("🚀 Execute via WebSocket")

with col2:
    st.subheader("Output Terminal")

    if execute_btn:
        if content:
            try:
                ws = create_connection("ws://localhost:8000/ws")

                with st.status("Running in Workspace...", expanded=True) as status:
                    ws.send(content)
                    st.write("📦 Code sent to Worker...")

                    result = ws.recv()
                    status.update(label="Execution Complete!", state="complete", expanded=False)

                st.success("Response received!")
                st.code(result, language="bash")
                ws.close()

            except Exception as e:
                st.error(f"❌ Connection Error: {e}")
        else:
            st.warning("⚠️ The editor is empty.")
    else:
        st.info("Files in the sidebar will be mounted at the current directory during execution.")

st.markdown("---")
st.markdown("**Architecture:** `Streamlit` → `FastAPI` → `Redis` → `Worker` → `Docker (Mounted Volume)`")