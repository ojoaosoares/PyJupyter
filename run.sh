#!/bin/bash

# Cores para facilitar a leitura no terminal
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # Sem cor

echo -e "${BLUE}🚀 Iniciando o ecossistema AsyncPy-Shell...${NC}"

# 1. Limpeza de portas (Evita o erro de 'Port already in use')
echo -e "${YELLOW}🧹 Limpando processos antigos nas portas 8000 e 6543...${NC}"
fuser -k 8000/tcp 6543/tcp 2>/dev/null

# 2. Iniciar Infraestrutura (Redis)
echo -e "${GREEN}📦 Garatindo que o Redis está rodando...${NC}"
sudo service redis-server start

# 3. Ativar Ambiente Virtual
if [ -d ".venv" ]; then
    source .venv/bin/activate
else
    echo "❌ Erro: Ambiente virtual .venv não encontrado."
    exit 1
fi

# 4. Iniciar Celery Worker (Execução)
echo -e "${GREEN}⚙️  Iniciando Celery Worker...${NC}"
celery -A app.core.executor worker --loglevel=error &
WORKER_PID=$!

# 5. Iniciar FastAPI Server (Backend - Porta 8000)
echo -e "${GREEN}🌐 Iniciando API Backend (Porta 8000)...${NC}"
uvicorn app.backend.server:app --port 8000 --log-level error &
BACKEND_PID=$!

# 6. Iniciar Streamlit (Frontend - Porta 6543)
echo -e "${GREEN}🎨 Iniciando Interface PulsePy (Porta 6543)...${NC}"
streamlit run app/frontend/interface.py --server.port 6543 --server.headless true &
FRONTEND_PID=$!

# Função para encerrar todos os processos ao apertar Ctrl+C
function cleanup {
    echo -e "\n${YELLOW}🛑 Encerrando todos os serviços...${NC}"
    kill $WORKER_PID $BACKEND_PID $FRONTEND_PID
    echo -e "${BLUE}✅ AsyncPy-Shell finalizado com sucesso.${NC}"
    exit
}

# Captura o sinal de interrupção (Ctrl+C)
trap cleanup SIGINT

echo -e "${BLUE}✨ Tudo pronto! Acesse: http://localhost:6543${NC}"
echo -e "${YELLOW}Pressione Ctrl+C para parar todos os serviços.${NC}"

# Mantém o script rodando
wait
