from celery import Celery
import sys
from io import StringIO

app = Celery('tasks', broker='redis://localhost:6379/0', backend='redis://localhost:6379/0')

@app.task
def execute_python_code(code):
    output_buffer = StringIO()
    sys.stdout = output_buffer

    try:
        exec(code)
        result = output_buffer.getvalue()
    except Exception as e:
        result = f"Erro de Execução: {str(e)}"
    finally:
        sys.stdout = sys.__stdout__

    return result
