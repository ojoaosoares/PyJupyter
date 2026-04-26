from fastapi import FastAPI, WebSocket
from app.core.executor import execute_python_code
import asyncio

app = FastAPI()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            # Recebe o código do Streamlit
            code = await websocket.receive_text()

            # Dispara a tarefa no Celery (envia para o Redis)
            task = execute_python_code.delay(code)

            # Polling assíncrono para verificar se a tarefa terminou
            # Isso evita que o .get() bloqueie o loop de eventos do FastAPI
            while not task.ready():
                await asyncio.sleep(0.5)

            # Obtém o resultado final
            result = str(task.result)

            # Envia de volta para o Frontend
            await websocket.send_text(result)

    except Exception as e:
        print(f"Conexão encerrada ou erro no socket: {e}")
