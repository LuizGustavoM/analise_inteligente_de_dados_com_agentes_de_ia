"""Camada de métricas de negócio do Data Pilot.

Todas as métricas de receita, pedidos, ticket médio e clientes consideram apenas
pedidos com status 'concluido'. A taxa de cancelamento compara pedidos
'cancelado' com o total de pedidos da base (ou da categoria filtrada).
"""

from __future__ import annotations

import pandas as pd


def _apply_category_filter(df: pd.DataFrame, category: str | None = None) -> pd.DataFrame:
    """Filtra o DataFrame por categoria quando informada."""
    if not category or category.strip().lower() in {"todas", "all", ""}:
        return df
    mask = df["category"].str.lower() == category.strip().lower()
    return df[mask]


def _completed_orders(df: pd.DataFrame, category: str | None = None) -> pd.DataFrame:
    """Retorna apenas os pedidos concluídos (opcionalmente filtrados por categoria)."""
    filtered = _apply_category_filter(df, category)
    return filtered[filtered["status"] == "concluido"]


def get_total_revenue(df: pd.DataFrame, category: str | None = None) -> float:
    """Calcula a receita total dos pedidos concluídos."""
    completed = _completed_orders(df, category)
    return round(float(completed["revenue"].sum()), 2)


def get_total_orders(df: pd.DataFrame, category: str | None = None) -> int:
    """Conta o total de pedidos concluídos."""
    completed = _completed_orders(df, category)
    return int(completed["order_id"].nunique())


def get_average_ticket(df: pd.DataFrame, category: str | None = None) -> float:
    """Calcula o ticket médio (receita total / pedidos concluídos)."""
    orders = get_total_orders(df, category)
    if orders == 0:
        return 0.0
    return round(get_total_revenue(df, category) / orders, 2)


def get_unique_customers(df: pd.DataFrame, category: str | None = None) -> int:
    """Conta os clientes únicos com pedidos concluídos."""
    completed = _completed_orders(df, category)
    return int(completed["customer_id"].nunique())


def get_average_revenue_per_customer(df: pd.DataFrame, category: str | None = None) -> float:
    """Métrica nova: calcula a receita média por cliente único (pedidos concluídos)."""
    customers = get_unique_customers(df, category)
    if customers == 0:
        return 0.0
    return round(get_total_revenue(df, category) / customers, 2)


def get_cancellation_rate(df: pd.DataFrame, category: str | None = None) -> float:
    """Calcula a taxa de cancelamento em percentual (0 a 100)."""
    filtered = _apply_category_filter(df, category)
    total = len(filtered)
    if total == 0:
        return 0.0
    cancelled = int((filtered["status"] == "cancelado").sum())
    return round((cancelled / total) * 100, 2)


def get_monthly_revenue(df: pd.DataFrame, category: str | None = None) -> pd.DataFrame:
    """Retorna a receita mensal (YYYY-MM) dos pedidos concluídos ordenada no tempo."""
    completed = _completed_orders(df, category).copy()
    if completed.empty:
        return pd.DataFrame(columns=["month", "revenue", "orders"])

    completed["month"] = completed["order_date"].dt.to_period("M").astype(str)
    monthly = (
        completed.groupby("month", as_index=False)
        .agg(revenue=("revenue", "sum"), orders=("order_id", "nunique"))
        .sort_values("month")
        .reset_index(drop=True)
    )
    monthly["revenue"] = monthly["revenue"].round(2)
    return monthly


def get_top_cities(
    df: pd.DataFrame, top_n: int = 5, category: str | None = None
) -> pd.DataFrame:
    """Gráfico novo: retorna as N cidades com maior receita em pedidos concluídos."""
    completed = _completed_orders(df, category)
    if completed.empty:
        return pd.DataFrame(columns=["city", "revenue", "orders"])

    cities = (
        completed.groupby("city", as_index=False)
        .agg(revenue=("revenue", "sum"), orders=("order_id", "nunique"))
        .sort_values("revenue", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )
    cities["revenue"] = cities["revenue"].round(2)
    return cities


def get_revenue_by_period(
    df: pd.DataFrame,
    start_date: str,
    end_date: str,
    category: str | None = None,
) -> dict:
    """Intenção nova com parâmetros: calcula métricas concluídas em um intervalo de datas."""
    start = pd.to_datetime(start_date, errors="coerce")
    end = pd.to_datetime(end_date, errors="coerce")
    if pd.isna(start) or pd.isna(end):
        return {"error": "Datas inválidas. Use o formato YYYY-MM-DD (ex: 2025-01-01)."}
    if start > end:
        return {"error": "A data inicial não pode ser maior que a data final."}

    completed = _completed_orders(df, category)
    period_df = completed[(completed["order_date"] >= start) & (completed["order_date"] <= end)]

    revenue = round(float(period_df["revenue"].sum()), 2)
    orders = int(period_df["order_id"].nunique())
    customers = int(period_df["customer_id"].nunique())
    avg_ticket = round(revenue / orders, 2) if orders > 0 else 0.0

    return {
        "start_date": start.strftime("%Y-%m-%d"),
        "end_date": end.strftime("%Y-%m-%d"),
        "category": category or "Todas",
        "revenue": revenue,
        "orders": orders,
        "unique_customers": customers,
        "average_ticket": avg_ticket,
    }
