import streamlit as st
from websocket import create_connection

st.title("⚡ AsyncPy-Shell (WebSocket Mode)")

WS_URL = "ws://localhost:8000/ws"

code_input = st.text_area("Digite seu código:", value='print("Executando via WebSocket!")')

if st.button("Executar via WebSocket"):
    try:
        ws = create_connection(WS_URL)

        with st.spinner("Enviando código pelo túnel WebSocket..."):
            ws.send(code_input)
            result = ws.recv()

        st.success("Resposta recebida!")
        st.code(result)

        ws.close()
    except Exception as e:
        st.error(f"Erro na conexão WebSocket: {e}")
