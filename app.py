"""Aplicação principal do Data Pilot (Painel de Vendas + Chat com os Dados)."""

from __future__ import annotations

import os
import plotly.express as px
import streamlit as st

from src.agent import DEFAULT_MODEL, ask_data_pilot
from src.data_prep import CLEAN_DATA_PATH, load_clean_sales, prepare_and_save_sales
from src.metrics import (
    get_average_revenue_per_customer,
    get_average_ticket,
    get_cancellation_rate,
    get_monthly_revenue,
    get_top_cities,
    get_total_orders,
    get_total_revenue,
    get_unique_customers,
)


st.set_page_config(
    page_title="Data Pilot — Painel de Vendas & Chat IA",
    page_icon="📊",
    layout="wide",
)


def format_brl(value: float) -> str:
    """Formata um número float no padrão monetário brasileiro."""
    formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


@st.cache_data
def get_sales_data():
    """Carrega a base limpa (gerando-a caso ainda não exista)."""
    if not CLEAN_DATA_PATH.exists():
        return prepare_and_save_sales()
    return load_clean_sales()


def render_dashboard(df) -> None:
    """Renderiza o menu de Painel de Vendas com filtros, KPIs e gráficos Plotly."""
    st.title("📊 Painel de Vendas")
    st.caption("Métricas calculadas em Python sobre pedidos concluídos (exceto taxa de cancelamento).")

    categories = ["Todas"] + sorted(df["category"].dropna().unique().tolist())
    selected_category = st.selectbox("Filtrar por categoria", categories)
    category_arg = None if selected_category == "Todas" else selected_category

    total_revenue = get_total_revenue(df, category_arg)
    total_orders = get_total_orders(df, category_arg)
    avg_ticket = get_average_ticket(df, category_arg)
    unique_customers = get_unique_customers(df, category_arg)
    avg_rev_customer = get_average_revenue_per_customer(df, category_arg)
    cancel_rate = get_cancellation_rate(df, category_arg)

    col1, col2, col3 = st.columns(3)
    col1.metric("Receita Total", format_brl(total_revenue))
    col2.metric("Pedidos Concluídos", f"{total_orders:,}".replace(",", "."))
    col3.metric("Ticket Médio", format_brl(avg_ticket))

    col4, col5, col6 = st.columns(3)
    col4.metric("Clientes Únicos", f"{unique_customers:,}".replace(",", "."))
    col5.metric("Receita Média / Cliente", format_brl(avg_rev_customer))
    col6.metric("Taxa de Cancelamento", f"{cancel_rate:.2f}%".replace(".", ","))

    st.divider()

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.subheader("Receita por Mês")
        monthly_df = get_monthly_revenue(df, category_arg)
        if monthly_df.empty:
            st.info("Sem pedidos concluídos para exibir a evolução mensal.")
        else:
            fig_monthly = px.bar(
                monthly_df,
                x="month",
                y="revenue",
                text_auto=".2s",
                labels={"month": "Mês", "revenue": "Receita (R$)"},
                color_discrete_sequence=["#2563EB"],
            )
            fig_monthly.update_layout(xaxis_tickangle=-35, margin=dict(t=20, b=40))
            st.plotly_chart(fig_monthly, use_container_width=True)

    with chart_col2:
        st.subheader("Top 5 Cidades que Mais Vendem")
        cities_df = get_top_cities(df, top_n=5, category=category_arg)
        if cities_df.empty:
            st.info("Sem pedidos concluídos para exibir o ranking de cidades.")
        else:
            fig_cities = px.bar(
                cities_df.sort_values("revenue", ascending=True),
                x="revenue",
                y="city",
                orientation="h",
                text_auto=".2s",
                labels={"city": "Cidade", "revenue": "Receita (R$)"},
                color_discrete_sequence=["#059669"],
            )
            fig_cities.update_layout(margin=dict(t=20, b=40))
            st.plotly_chart(fig_cities, use_container_width=True)


def render_chat(df) -> None:
    """Renderiza o menu de Conversa com os Dados usando tool calling no OpenRouter."""
    st.title("💬 Conversa com os Dados")
    st.caption(
        "Pergunte em português sobre as vendas. O modelo escolhe qual função Python chamar "
        "e explica apenas os números calculados pelo código."
    )

    with st.expander("Exemplos de perguntas que você pode fazer"):
        st.markdown(
            "- Qual foi a receita total e quantos pedidos concluídos tivemos?\n"
            "- Qual é o ticket médio da categoria Eletrônicos?\n"
            "- Qual é a receita média por cliente e quantos clientes únicos compraram?\n"
            "- Quais são as 5 cidades que mais vendem?\n"
            "- Qual foi a receita entre 2025-01-01 e 2025-03-31?\n"
            "- Qual é a taxa de cancelamento geral?"
        )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("tools_used"):
                with st.expander("Ferramentas chamadas nesta resposta"):
                    for tool in msg["tools_used"]:
                        st.markdown(f"**`{tool['name']}`** — argumentos: `{tool['arguments']}`")
                        st.code(tool["result"], language="json")

    prompt = st.chat_input("Faça uma pergunta sobre as vendas...")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Consultando ferramentas e formulando resposta..."):
                response = ask_data_pilot(
                    question=prompt,
                    df=df,
                    history=st.session_state.messages[:-1],
                )
            st.markdown(response.answer)
            if response.tools_used:
                with st.expander("Ferramentas chamadas nesta resposta"):
                    for tool in response.tools_used:
                        st.markdown(f"**`{tool['name']}`** — argumentos: `{tool['arguments']}`")
                        st.code(tool["result"], language="json")

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": response.answer,
                "tools_used": response.tools_used,
            }
        )


def main() -> None:
    """Ponto de entrada da aplicação Streamlit."""
    df = get_sales_data()

    with st.sidebar:
        st.header("🚀 Data Pilot")
        menu = st.radio(
            "Navegação",
            ["Painel de Vendas", "Conversa com os Dados"],
            index=0,
        )
        st.divider()
        model_name = os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL)
        st.caption(f"Modelo OpenRouter: `{model_name}`")
        st.caption(f"Registros carregados: **{len(df)}**")

    if menu == "Painel de Vendas":
        render_dashboard(df)
    else:
        render_chat(df)


if __name__ == "__main__":
    main()
