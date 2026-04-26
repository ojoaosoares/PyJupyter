#!/bin/bash

# Cores para facilitar a leitura no terminal
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${BLUE}🚀 Starting AsyncPy-Shell Ecosystem (Persistent Workspace Mode)...${NC}"

# 1. Limpeza Inicial
echo -e "${YELLOW}🧹 Cleaning up previous sessions...${NC}"
fuser -k 8000/tcp 6543/tcp 2>/dev/null
docker rm -f python_pool_1 python_pool_2 python_pool_3 2>/dev/null

# 2. Iniciar Infraestrutura
echo -e "${GREEN}📦 Starting Redis Server...${NC}"
sudo service redis-server start

# 3. Criação da Warm Pool com Volume de Workspace
echo -e "${BLUE}🐳 Provisioning Warm Pool with Mounted Volumes...${NC}"

# Garante que a pasta de arquivos existe no host antes de montar
mkdir -p user_storage

for i in {1..3}; do
  docker run -d \
    --name "python_pool_$i" \
    -v "$(pwd)/user_storage:/workspace" \
    --workdir "/workspace" \
    --read-only \
    --tmpfs /tmp:rw,size=16m \
    --network none \
    --memory 128m \
    python:3.12-slim \
    sleep infinity > /dev/null
  echo -e "   ✅ Container python_pool_$i: MOUNTED on /workspace"
done

# 4. Ativar Ambiente Virtual
if [ -d ".venv" ]; then
    source .venv/bin/activate
    export PYTHONPATH=$PYTHONPATH:$(pwd)
    export PYTHONUNBUFFERED=1
else
    echo -e "${RED}❌ Error: .venv not found.${NC}"
    exit 1
fi

# 5. Iniciar Celery Worker
echo -e "${GREEN}⚙️  Starting Celery Worker...${NC}"
celery -A app.core.executor worker --loglevel=INFO &
WORKER_PID=$!

# 6. Iniciar FastAPI Server
echo -e "${GREEN}🌐 Starting Backend API...${NC}"
uvicorn app.backend.server:app --port 8000 --log-level info &
BACKEND_PID=$!

# 7. Iniciar Streamlit
echo -e "${GREEN}🎨 Starting Frontend Interface...${NC}"
streamlit run app/frontend/interface.py --server.port 6543 --server.headless true &
FRONTEND_PID=$!

# Função de encerramento completa
function cleanup {
    echo -e "\n${YELLOW}🛑 Shutting down services and destroying pool...${NC}"
    kill $WORKER_PID $BACKEND_PID $FRONTEND_PID 2>/dev/null
    pkill -P $$ 2>/dev/null
    docker rm -f python_pool_1 python_pool_2 python_pool_3 > /dev/null 2>&1
    echo -e "${BLUE}✅ Cleanup complete. Workspace preserved in ./user_storage${NC}"
    exit
}

trap cleanup SIGINT

echo -e "${BLUE}✨ System is UP! URL: http://localhost:6543${NC}"
echo -e "${YELLOW}Logs will appear below. Press Ctrl+C to stop.${NC}"

wait