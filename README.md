# Data Pilot

Painel de vendas interativo em Python (**Streamlit** + **Plotly**) integrado a um **agente conversacional via OpenRouter** (sem framework de agentes), onde **o Python calcula e a IA apenas explica**.

Você faz perguntas em português sobre o desempenho da loja, o modelo escolhe sozinho qual ferramenta Python chamar, recebe o resultado exato calculado pelo código e responde com base nos dados reais — sem inventar números.

---

## O que o Data Pilot faz e de onde vêm os dados

- **Camada de Dados (`src/data_prep.py`)**: Lê a planilha bruta `data/raw/sales.csv` (base sintética de pedidos de uma loja de e-commerce gerada por `scripts/generate_sample_data.py`), converte datas em formatos mistos, padroniza o `status` (`concluido`, `cancelado`, `pendente`), remove pedidos duplicados e calcula a coluna `revenue` (`quantity * unit_price`). O arquivo tratado é salvo em `data/processed/sales_clean.csv` usando `;` como separador e `,` como decimal, e lido com os mesmos parâmetros.
- **Camada de Métricas (`src/metrics.py`)**: Funções puras em Python para cada pergunta de negócio, sempre considerando pedidos **concluídos** (exceto a taxa de cancelamento, que compara cancelados sobre o total).
- **Painel de Vendas (`app.py`)**: Interface Streamlit com filtro por categoria, cards de KPIs e gráficos interativos em Plotly (receita mensal e Top 5 cidades).
- **Conversa com os Dados (`src/tools.py` e `src/agent.py`)**: Chat conectado ao OpenRouter (`openrouter/free` por padrão) utilizando _Function Calling_ nativo via SDK `openai`. Os números exibidos no chat vêm das mesmas funções do painel.

---

## Ferramentas disponíveis para o agente

O modelo recebe a lista de ferramentas abaixo (com nome, descrição e parâmetros em JSON Schema) e decide qual chamar de acordo com a pergunta:

| Ferramenta                         | O que calcula                                     | Parâmetros                                      |
| ---------------------------------- | ------------------------------------------------- | ----------------------------------------------- |
| `get_total_revenue`                | Receita total de pedidos concluídos               | `category` (opcional)                           |
| `get_total_orders`                 | Quantidade de pedidos concluídos                  | `category` (opcional)                           |
| `get_average_ticket`               | Ticket médio por pedido concluído                 | `category` (opcional)                           |
| `get_unique_customers`             | Clientes únicos com pedidos concluídos            | `category` (opcional)                           |
| `get_average_revenue_per_customer` | Receita média por cliente único                   | `category` (opcional)                           |
| `get_cancellation_rate`            | Taxa de cancelamento (%) sobre o total            | `category` (opcional)                           |
| `get_monthly_revenue`              | Série mensal de receita e pedidos                 | `category` (opcional)                           |
| `get_top_cities`                   | Ranking das cidades que mais vendem               | `top_n` (padrão 5), `category` (opcional)       |
| `get_revenue_by_period`            | Receita, pedidos, clientes e ticket em um período | `start_date`, `end_date`, `category` (opcional) |

---

## Melhorias implementadas além do básico

1. **Métrica nova**: **Receita média por cliente** (`get_average_revenue_per_customer`), exibida nos cards do painel e disponível como ferramenta no chat.
2. **Gráfico novo**: **Top 5 cidades que mais vendem** (`get_top_cities`), com gráfico de barras horizontais no Plotly e ferramenta dedicada no chat.
3. **Intenção nova com parâmetros**: **Consulta por período de datas** (`get_revenue_by_period`), permitindo perguntar ao chat sobre intervalos específicos (ex.: _"Qual foi a receita entre 2025-01-01 e 2025-03-31?"_).
4. **Qualidade e testes**: Suíte de testes automatizados com `pytest` em `tests/test_metrics_and_tools.py` validando limpeza, persistência `;`/`,`, métricas e execução das ferramentas.

---

## Como instalar, configurar e rodar

### 1. Clonar o repositório e criar ambiente virtual

```bash
git clone <url-do-seu-repositorio>
cd Projeto
python -m venv .venv
```

Ative o ambiente virtual:

- **Windows (PowerShell)**:
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **Linux/macOS**:
  ```bash
  source .venv/bin/activate
  ```

### 2. Instalar dependências

```bash
pip install -r requirements.txt
```

### 3. Configurar o `.env`

Copie o arquivo `.env.example` para `.env` e informe sua chave gratuita do [OpenRouter](https://openrouter.ai/):

```bash
cp .env.example .env
```

Conteúdo esperado no `.env`:

```env
OPENROUTER_API_KEY=sua_chave_openrouter_aqui
OPENROUTER_MODEL=openrouter/free
```

> **Nota**: Modelos gratuitos no OpenRouter possuem limite de uso e podem variar de disponibilidade. Caso troque de modelo, verifique no OpenRouter se o modelo escolhido suporta **Tool Calling** (_Function Calling_).

### 4. Preparar os dados (opcional — o app também gera automaticamente se faltar)

```bash
python scripts/generate_sample_data.py
python -m src.data_prep
```

### 5. Executar o Data Pilot

```bash
streamlit run app.py
```

### 6. Rodar os testes automatizados

```bash
pytest
```

---

## Estrutura do projeto

```text
├── .env.example                  # Modelo de variáveis de ambiente
├── .gitignore                    # Ignora .env, .venv e caches
├── README.md                     # Documentação do projeto
├── requirements.txt              # Dependências Python
├── app.py                        # Aplicação Streamlit (Painel + Chat)
├── data/
│   ├── raw/
│   │   └── sales.csv             # Base bruta de vendas
│   └── processed/
│       └── sales_clean.csv       # Base limpa (sep=';', decimal=',')
├── scripts/
│   └── generate_sample_data.py   # Gerador da base bruta de exemplo
├── src/
│   ├── __init__.py
│   ├── agent.py                  # Cliente OpenRouter + loop de tool calling
│   ├── data_prep.py              # Limpeza e padronização dos dados
│   ├── metrics.py                # Funções de cálculo das métricas
│   └── tools.py                  # Schemas e executor das ferramentas
└── tests/
    └── test_metrics_and_tools.py # Testes unitários com pytest
```
