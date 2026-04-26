import subprocess
import base64
import os
from celery import Celery
from RestrictedPython import compile_restricted

# Configuração do Celery
app = Celery('tasks',
             broker='redis://localhost:6379/0',
             backend='redis://localhost:6379/0')

@app.task(name="execute_python_code")
def execute_python_code(code):
    # 1. Segurança Estática: RestrictedPython
    try:
        compile_restricted(code, '<string>', 'exec')
    except Exception as e:
        return f"🔒 Bloqueio de Segurança: {str(e)}"

    # 2. Segurança de Runtime: Sandboxing com Docker via Subprocess
    try:
        # Codifica o código em Base64 para evitar problemas com aspas no shell
        encoded_code = base64.b64encode(code.encode()).decode()

        # Comando para decodificar e rodar dentro do container isolado
        # --network none: Bloqueia acesso à internet
        # --memory 128m: Limita uso de RAM
        docker_cmd = [
            "docker", "run", "--rm",
            "--network", "none",
            "--memory", "128m",
            "python:3.12-slim",
            "sh", "-c", f"echo {encoded_code} | base64 -d | python3"
        ]

        # Executa o comando com um timeout real de 30 segundos
        process = subprocess.run(
            docker_cmd,
            capture_output=True,
            text=True,
            timeout=30
        )

        if process.returncode == 0:
            return process.stdout.strip() if process.stdout else "Código executado com sucesso (sem saída)."
        else:
            # Retorna o erro que aconteceu dentro do container (ex: erro de sintaxe)
            return f"Erro de Execução:\n{process.stderr}"

    except subprocess.TimeoutExpired:
        return "⏳ Erro: O tempo limite de 30s foi atingido (Docker lento ou Loop Infinito)."
    except Exception as e:
        return f"Erro Crítico no Motor: {str(e)}"
