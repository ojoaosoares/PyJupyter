import streamlit as st
from websocket import create_connection
from streamlit_monaco import st_monaco

st.set_page_config(
    page_title="AsyncPy Shell",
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
    .stButton>button:hover {
        background-color: #ff3333;
        border: 1px solid white;
    }
    </style>
    """, unsafe_allow_html=True)

st.title("⚡ AsyncPy-Shell Professional IDE")
st.caption("Isolated asynchronous execution environment via Docker & Celery")

col1, col2 = st.columns([0.6, 0.4])

with col1:
    st.subheader("Code Editor")
    content = st_monaco(
        value='print("Hello from the isolated environment!")
# Try an infinite loop to test the timeout
# for i in range(10):
#    print(f"Line {i}")',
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

                with st.status("Sending to the Worker...", expanded=True) as status:
                    ws.send(content)
                    st.write("📦 Code sent to the Redis queue...")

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
        st.info("Awaiting execution... The code will be processed in a disposable Docker container.")

st.markdown("---")
st.markdown(
    """
    **Architecture:** `Streamlit` → `FastAPI (WebSockets)` → `Redis` → `Celery Worker` → `Docker Container`.
    """
)
