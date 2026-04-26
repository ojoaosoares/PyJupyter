from fastapi import FastAPI, WebSocket
from app.core.executor import execute_python_code
import asyncio

app = FastAPI()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            code = await websocket.receive_text()

            task = execute_python_code.delay(code)

            while not task.ready():
                await asyncio.sleep(0.5)

            result = str(task.result)

            await websocket.send_text(result)

    except Exception as e:
        print(f"Conexão encerrada ou erro no socket: {e}")
