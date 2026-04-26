#!/bin/bash

# Cores para facilitar a leitura no terminal
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${BLUE}🚀 Starting AsyncPy-Shell Ecosystem (Warm Pool Mode)...${NC}"

# 1. Limpeza Inicial (Portas e Containers antigos)
echo -e "${YELLOW}🧹 Cleaning up previous sessions...${NC}"
fuser -k 8000/tcp 6543/tcp 2>/dev/null
docker rm -f python_pool_1 python_pool_2 python_pool_3 2>/dev/null

# 2. Iniciar Infraestrutura (Redis)
echo -e "${GREEN}📦 Starting Redis Server...${NC}"
sudo service redis-server start

# 3. Criação da Warm Pool Segura
echo -e "${BLUE}🐳 Provisioning Warm Pool (3 instances)...${NC}"
for i in {1..3}; do
  docker run -d \
    --name "python_pool_$i" \
    --read-only \
    --tmpfs /tmp:rw,size=16m \
    --network none \
    --memory 128m \
    python:3.12-slim \
    sleep infinity > /dev/null
  echo -e "   ✅ Container python_pool_$i: READY"
done

# 4. Ativar Ambiente Virtual e Configurações Python
if [ -d ".venv" ]; then
    source .venv/bin/activate
    export PYTHONPATH=$PYTHONPATH:$(pwd)
    # Garante que os logs apareçam instantaneamente
    export PYTHONUNBUFFERED=1
else
    echo -e "${RED}❌ Error: .venv not found.${NC}"
    exit 1
fi

# 5. Iniciar Celery Worker (Ajustado para loglevel INFO)
echo -e "${GREEN}⚙️  Starting Celery Worker (Logging: INFO)...${NC}"
celery -A app.core.executor worker --loglevel=INFO &
WORKER_PID=$!

# 6. Iniciar FastAPI Server
echo -e "${GREEN}🌐 Starting Backend API (Port: 8000)...${NC}"
uvicorn app.backend.server:app --port 8000 --log-level info &
BACKEND_PID=$!

# 7. Iniciar Streamlit
echo -e "${GREEN}🎨 Starting Frontend Interface (Port: 6543)...${NC}"
streamlit run app/frontend/interface.py --server.port 6543 --server.headless true &
FRONTEND_PID=$!

# Função de encerramento completa
function cleanup {
    echo -e "\n${YELLOW}🛑 Shutting down services and destroying pool...${NC}"

    # Mata os processos de software de forma limpa
    kill $WORKER_PID $BACKEND_PID $FRONTEND_PID 2>/dev/null

    # Garante que processos filhos não fiquem órfãos
    pkill -P $$ 2>/dev/null

    # Remove os containers da pool
    docker rm -f python_pool_1 python_pool_2 python_pool_3 > /dev/null 2>&1

    echo -e "${BLUE}✅ Cleanup complete. AsyncPy-Shell terminated.${NC}"
    exit
}

# Captura o sinal de interrupção (Ctrl+C)
trap cleanup SIGINT

echo -e "${BLUE}✨ System is UP! URL: http://localhost:6543${NC}"
echo -e "${YELLOW}Logs will appear below. Press Ctrl+C to stop.${NC}"

# Mantém o script rodando e monitorando os processos
wait
