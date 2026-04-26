import subprocess
import base64
import random
import os
from celery import Celery
from celery.utils.log import get_task_logger
from RestrictedPython import compile_restricted

logger = get_task_logger(__name__)

app = Celery('tasks',
             broker='redis://localhost:6379/0',
             backend='redis://localhost:6379/0')

POOL_CONTAINERS = ["python_pool_1", "python_pool_2", "python_pool_3"]

WORKSPACE_PATH = os.path.abspath("user_storage")

@app.task(name="execute_python_code", bind=True)
def execute_python_code(self, code):
    task_id = self.request.id
    logger.info(f"Task {task_id} | Execution request for workspace: {WORKSPACE_PATH}")

    try:
        compile_restricted(code, '<string>', 'exec')
        logger.info(f"Task {task_id} | Security check passed.")
    except Exception as e:
        logger.warning(f"Task {task_id} | Security block: {str(e)}")
        return f"🔒 Security Block: {str(e)}"

    encoded_code = base64.b64encode(code.encode()).decode()
    
    payload = f"cd /workspace && rm -rf /tmp/* && echo {encoded_code} | base64 -d | python3"

    target_container = random.choice(POOL_CONTAINERS)
    logger.info(f"Task {task_id} | Target container: {target_container}")

    try:
        process = subprocess.run(
            ["docker", "exec", target_container, "sh", "-c", payload],
            capture_output=True,
            text=True,
            timeout=10
        )

        if process.returncode == 0:
            logger.info(f"Task {task_id} | Success (Warm Pool).")
            return process.stdout.strip() if process.stdout else "Success (Pool)."
        else:
            if "Killed" in process.stderr:
                logger.error(f"Task {task_id} | OOM Kill detected.")
                return f"❌ Resource Limit Exceeded (Killed)"
            
            logger.error(f"Task {task_id} | Pool error: {process.stderr}")
            raise Exception("Pool execution failed")

    except Exception as e:
        logger.warning(f"Task {task_id} | Cold Start Fallback. Reason: {str(e)}")

        try:
            process = subprocess.run(
                ["docker", "run", "--rm", 
                 "-v", f"{WORKSPACE_PATH}:/workspace", 
                 "--workdir", "/workspace",            
                 "--network", "none", 
                 "--memory", "128m",
                 "python:3.12-slim", "sh", "-c", payload],
                capture_output=True,
                text=True,
                timeout=30
            )

            if process.returncode == 0:
                logger.info(f"Task {task_id} | Success (Cold Start).")
                return process.stdout.strip() if process.stdout else "Success (Cold Start)."
            else:
                logger.error(f"Task {task_id} | Cold Start failed.")
                return f"Cold Start Error:\n{process.stderr}"

        except subprocess.TimeoutExpired:
            logger.critical(f"Task {task_id} | Cold Start Timeout.")
            return "⏳ Error: Critical timeout reached."
        except Exception as critical_e:
            logger.critical(f"Task {task_id} | Engine Error: {str(critical_e)}")
            return f"Critical Engine Error: {str(critical_e)}"