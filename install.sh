#!/bin/bash
#
# Script para instalar as dependências de sistema do PyJupyter: Docker e Redis.
#

set -e

echo "Iniciando a instalação de dependências de sistema para o PyJupyter..."

# Verifica se o script está sendo executado como root
if [ "$(id -u)" -ne 0 ]; then
  echo "Este script precisa de privilégios de administrador para instalar pacotes."
  echo "Por favor, execute com 'sudo ./install.sh' ou como usuário root."
  exit 1
fi

# Função para adicionar o usuário ao grupo do Docker
add_user_to_docker_group() {
  if [ -n "$SUDO_USER" ]; then
    echo "Adicionando o usuário '$SUDO_USER' ao grupo 'docker'..."
    usermod -aG docker "$SUDO_USER"
    echo "Ação concluída. Pode ser necessário fazer logout e login para que as alterações tenham efeito."
  else
    echo "Aviso: Não foi possível detectar o usuário padrão. Pule a adição ao grupo do Docker."
    echo "Execute 'sudo usermod -aG docker \$USER' manualmente."
  fi
}

# Detecção do Gerenciador de Pacotes
if command -v apt-get &> /dev/null; then
    echo "Detectado sistema baseado em Debian (usando APT)."
    
    echo "Atualizando lista de pacotes..."
    apt-get update

    echo "Instalando Redis Server..."
    apt-get install -y redis-server

    echo "Instalando dependências para o repositório do Docker..."
    apt-get install -y ca-certificates curl gnupg
    
    echo "Adicionando a chave GPG oficial do Docker..."
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    chmod a+r /etc/apt/keyrings/docker.gpg

    echo "Configurando o repositório do Docker..."
    echo \
      "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
      $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
      tee /etc/apt/sources.list.d/docker.list > /dev/null
    
    apt-get update

    echo "Instalando Docker Engine..."
    apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

    add_user_to_docker_group

elif command -v dnf &> /dev/null; then
    echo "Detectado sistema baseado em Fedora/RHEL (usando DNF)."

    echo "Instalando Redis..."
    dnf install -y redis

    echo "Instalando o repositório 'docker-ce'..."
    dnf -y install dnf-plugins-core
    dnf config-manager --add-repo https://download.docker.com/linux/fedora/docker-ce.repo

    echo "Instalando Docker Engine..."
    dnf install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

    echo "Iniciando e habilitando o serviço do Docker..."
    systemctl start docker
    systemctl enable docker

    add_user_to_docker_group

elif command -v pacman &> /dev/null; then
    echo "Detectado sistema baseado em Arch (usando Pacman)."

    echo "Instalando Redis e Docker..."
    pacman -S --noconfirm redis docker

    echo "Iniciando e habilitando os serviços..."
    systemctl start redis
    systemctl enable redis
    systemctl start docker
    systemctl enable docker

    add_user_to_docker_group

else
    echo "Gerenciador de pacotes não suportado por este script."
    echo "Por favor, instale Docker e Redis manualmente."
    exit 1
fi

echo ""
echo "Instalação concluída com sucesso!"
echo "Lembre-se de fazer logout e login para usar o Docker sem 'sudo'."

exit 0
