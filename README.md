# PyJupyter

Um ambiente web para execução de código Python de forma isolada em contêineres, inspirado no funcionamento do Jupyter.

## Como Executar

1.  **Instalar Dependências do Sistema**:
    ```bash
    # Opcional: use o script para instalar Docker e Redis (requer sudo)
    sudo bash install.sh
    ```
2.  **Instalar Dependências Python**:
    ```bash
    # Crie e ative um ambiente virtual, depois instale os pacotes
    pip install -r requirements.txt
    ```
3.  **Execução**:
    ```bash
    # O script irá iniciar todos os serviços
    bash run.sh
    ```
4.  **Acesso**: A interface estará disponível em `http://localhost:6543`.

## Estrutura e Decisões de Implementação

A aplicação segue o fluxo: `Frontend (Streamlit)` -> `Backend (FastAPI)` -> `Fila (Celery/Redis)` -> `Executor (Docker)`.

-   **Docker para Isolamento**: Garante que o código do usuário execute em um ambiente limpo e seguro. O diretório `user_storage` é montado como um volume para permitir a manipulação de arquivos.
-   **Celery e Redis para Assincronia**: Desacopla a execução do código da interface web, impedindo que a UI trave enquanto aguarda a finalização de um script demorado.
-   **FastAPI para o Backend**: Escolhido pela sua performance e facilidade em criar APIs REST.
-   **Streamlit para o Frontend**: Utilizado para criar rapidamente uma interface funcional para este protótipo.

## Limitações da Solução Atual

-   **Sem Persistência de Kernel**: Cada execução é independente; variáveis ou imports não são mantidos entre execuções.
-   **Sem Autenticação**: A aplicação é para uso local e não possui sistema de login.
-   **Saída de Texto Simples**: A interface apenas exibe texto, sem suporte para renderizar gráficos, tabelas ou HTML.
-   **Interface de Bloco Único**: A UI é um único campo de texto, não um sistema de células como nos notebooks tradicionais.

## Próximos Passos (Melhorias)

Para evoluir o protótipo, as seguintes melhorias podem ser implementadas, organizadas por categoria:

### Funcionalidade Principal (Core)

-   **Kernel Persistente por Sessão**:
    -   **O que**: Associar uma sessão de usuário a um contêiner Docker específico para manter o estado (variáveis, imports) entre execuções.
    -   **Como**: No login, o backend designaria um contêiner do pool para o usuário. As requisições subsequentes seriam roteadas para o mesmo contêiner usando uma tabela de mapeamento (usuário -> contêiner) em Redis.
-   **Interface Baseada em Células**:
    -   **O que**: Substituir o `textarea` único por uma interface multi-células (código e markdown).
    -   **Como**: No frontend, gerenciar uma lista de células, cada uma com seu conteúdo e tipo. O botão de execução enviaria o conteúdo da célula ativa para o backend.
-   **Suporte a "Rich Output"**:
    -   **O que**: Renderizar gráficos, tabelas e HTML na interface.
    -   **Como**: O código no contêiner poderia usar uma biblioteca "wrapper" que intercepta saídas do Matplotlib ou DataFrames do Pandas, as converte para base64 (imagens) ou JSON/HTML, e as imprime em um formato estruturado. O frontend então detectaria esse formato e renderizaria o componente apropriado.

### Segurança (Security)

-   **Autenticação e Multi-Tenancy**:
    -   **O que**: Implementar um sistema de login para suportar múltiplos usuários de forma segura.
    -   **Como**: Adotar OAuth2 no FastAPI. Cada usuário teria seu próprio diretório no `user_storage`, e o contêiner associado montaria apenas o volume daquele usuário, garantindo isolamento completo dos arquivos.
-   **Análise Estática de Código (Linting)**:
    -   **O que**: Analisar o código em busca de padrões inseguros *antes* da execução.
    -   **Como**: Antes de enfileirar a tarefa no Celery, o backend passaria o código por um analisador como o `bandit`. Se vulnerabilidades conhecidas forem encontradas (ex: uso de `subprocess`), a execução seria bloqueada.
-   **Container Hardening Avançado**:
    -   **O que**: Reduzir ainda mais a superfície de ataque do contêiner de execução.
    -   **Como**: Utilizar imagens Docker "distroless" ou mínimas, executar o processo de Python como um usuário não-root dentro do contêiner e aplicar um perfil `seccomp` para limitar as chamadas de sistema (syscalls) permitidas.

### Escalabilidade (Scalability)

-   **Orquestração com Kubernetes (K8s)**:
    -   **O que**: Migrar a aplicação para um cluster Kubernetes para obter auto-scaling e alta disponibilidade.
    -   **Como**: "Containerizar" cada componente (FastAPI, Streamlit, Celery Worker) e criar manifestos de deployment para o K8s. Utilizar um Horizontal Pod Autoscaler (HPA) para a API e o KEDA (Kubernetes Event-driven Autoscaling) para escalar os workers Celery com base no tamanho da fila do Redis.
-   **Sistema de Arquivos Distribuído**:
    -   **O que**: Garantir que o `user_storage` seja acessível por qualquer worker em qualquer nó do cluster.
    -   **Como**: Substituir o volume local por uma solução de armazenamento compartilhado como NFS, GlusterFS, ou um serviço de nuvem (ex: AWS EFS, Google Filestore).

### Performance

-   **Cache de Resultados**:
    -   **O que**: Evitar re-execuções desnecessárias de código determinístico.
    -   **Como**: O backend poderia calcular um hash do conteúdo da célula. Antes de executar, ele verificaria em um cache (Redis) se já existe um resultado para aquele hash. Se sim, o resultado em cache seria retornado imediatamente.
-   **Warm-up de Processos**:
    -   **O que**: Reduzir a latência da primeira execução em um contêiner "quente".
    -   **Como**: Além de ter o contêiner rodando, o script de inicialização do contêiner poderia iniciar um processo Python e pré-importar bibliotecas pesadas (pandas, numpy). O código do usuário seria então injetado nesse processo já "aquecido".

### Observabilidade (Observability)

-   **Tracing Distribuído**:
    -   **O que**: Rastrear uma única requisição através de todos os micro-serviços (Streamlit -> FastAPI -> Celery -> Worker).
    -   **Como**: Integrar o OpenTelemetry em todos os componentes da aplicação. Isso permitiria visualizar o tempo gasto em cada etapa em uma plataforma como Jaeger ou Grafana Tempo, facilitando a identificação de gargalos.
-   **Métricas e Alertas**:
    -   **O que**: Coletar métricas detalhadas e ser notificado sobre problemas.
    -   **Como**: Expor métricas (via `prometheus-client`) sobre o tempo de execução das tarefas, taxa de erro, e tamanho da fila. Configurar alertas no Alertmanager para disparar se, por exemplo, a latência média de uma tarefa exceder um limiar ou a fila crescer indefinidamente.
