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
st.caption("Ambiente de execução assíncrona isolado via Docker & Celery")

col1, col2 = st.columns([0.6, 0.4])

with col1:
    st.subheader("Editor de Código")
    content = st_monaco(
        value='print("Olá do ambiente isolado!")\n# Tente um loop infinito para testar o timeout\n# for i in range(10):\n#    print(f"Linha {i}")',
        height="400px",
        language="python",
        theme="vs-dark",
    )

    execute_btn = st.button("🚀 Executar via WebSocket")

with col2:
    st.subheader("Terminal de Saída")

    if execute_btn:
        if content:
            try:
                ws = create_connection("ws://localhost:8000/ws")

                with st.status("Enviando para o Worker...", expanded=True) as status:
                    ws.send(content)
                    st.write("📦 Código enviado para a fila Redis...")

                    result = ws.recv()
                    status.update(label="Execução Concluída!", state="complete", expanded=False)

                st.success("Resposta recebida!")
                st.code(result, language="bash")
                ws.close()

            except Exception as e:
                st.error(f"❌ Erro de Conexão: {e}")
        else:
            st.warning("⚠️ O editor está vazio.")
    else:
        st.info("Aguardando execução... O código será processado em um container Docker descartável.")

st.markdown("---")
st.markdown(
    """
    **Arquitetura:** `Streamlit` → `FastAPI (WebSockets)` → `Redis` → `Celery Worker` → `Docker Container`.
    """
)
