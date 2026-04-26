from fastapi import FastAPI, WebSocket
from app.core.executor import execute_python_code

app = FastAPI()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            code = await websocket.receive_text()

            task = execute_python_code.delay(code)

            result = task.get(timeout=10)

            await websocket.send_text(result)
    except Exception as e:
        print(f"Conexão encerrada ou erro: {e}")
