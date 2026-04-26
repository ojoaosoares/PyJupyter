import subprocess
import base64
import random
from celery import Celery
from celery.utils.log import get_task_logger
from RestrictedPython import compile_restricted

# Logger configuration
logger = get_task_logger(__name__)

app = Celery('tasks',
             broker='redis://localhost:6379/0',
             backend='redis://localhost:6379/0')

POOL_CONTAINERS = ["python_pool_1", "python_pool_2", "python_pool_3"]

@app.task(name="execute_python_code", bind=True)
def execute_python_code(self, code):
    task_id = self.request.id
    logger.info(f"Task {task_id} | Received execution request.")

    # 1. Security Analysis
    try:
        compile_restricted(code, '<string>', 'exec')
        logger.info(f"Task {task_id} | Security check passed.")
    except Exception as e:
        logger.warning(f"Task {task_id} | Security block: {str(e)}")
        return f"🔒 Security Block: {str(e)}"

    encoded_code = base64.b64encode(code.encode()).decode()
    payload = f"rm -rf /tmp/* && echo {encoded_code} | base64 -d | python3"

    # 2. Attempting Warm Pool Execution
    target_container = random.choice(POOL_CONTAINERS)
    logger.info(f"Task {task_id} | Attempting Warm Pool execution on: {target_container}")

    try:
        process = subprocess.run(
            ["docker", "exec", target_container, "sh", "-c", payload],
            capture_output=True,
            text=True,
            timeout=10
        )

        if process.returncode == 0:
            logger.info(f"Task {task_id} | Success via Warm Pool ({target_container}).")
            return process.stdout.strip() if process.stdout else "Success (Pool)."
        else:
            # Check for OOM Kill in the pool
            if "Killed" in process.stderr:
                logger.error(f"Task {task_id} | Resource Limit: Process killed in Pool.")
                return f"❌ Resource Limit Exceeded (Killed)"

            logger.error(f"Task {task_id} | Pool execution failed. stderr: {process.stderr}")
            # Raising exception to trigger the fallback (Cold Start)
            raise Exception("Pool execution returned non-zero")

    except Exception as e:
        # 3. Fallback to Cold Start
        logger.warning(f"Task {task_id} | Falling back to Cold Start. Reason: {str(e)}")

        try:
            process = subprocess.run(
                ["docker", "run", "--rm", "--network", "none", "--memory", "128m",
                 "python:3.12-slim", "sh", "-c", payload],
                capture_output=True,
                text=True,
                timeout=30
            )

            if process.returncode == 0:
                logger.info(f"Task {task_id} | Success via Cold Start.")
                return process.stdout.strip() if process.stdout else "Success (Cold Start)."
            else:
                logger.error(f"Task {task_id} | Cold Start failed. stderr: {process.stderr}")
                return f"Cold Start Error:\n{process.stderr}"

        except subprocess.TimeoutExpired:
            logger.critical(f"Task {task_id} | Critical: Cold Start timed out.")
            return "⏳ Error: Critical timeout reached."
        except Exception as critical_e:
            logger.critical(f"Task {task_id} | Unexpected Error: {str(critical_e)}")
            return f"Critical Engine Error: {str(critical_e)}"
