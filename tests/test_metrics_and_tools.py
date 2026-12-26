"""Testes unitários para preparação de dados, métricas, ferramentas e agente."""

from pathlib import Path
import json
import pandas as pd
import pytest

from src.data_prep import clean_sales_dataframe, load_clean_sales, prepare_and_save_sales
from src.metrics import (
    get_average_revenue_per_customer,
    get_average_ticket,
    get_cancellation_rate,
    get_monthly_revenue,
    get_revenue_by_period,
    get_top_cities,
    get_total_orders,
    get_total_revenue,
    get_unique_customers,
)
from src.tools import TOOLS, execute_tool
from src.agent import ask_data_pilot


@pytest.fixture
def raw_sample_df() -> pd.DataFrame:
    """DataFrame bruto pequeno com duplicata, datas mistas e status variados."""
    return pd.DataFrame(
        [
            {
                "order_id": "PED-1",
                "order_date": "2025-01-10",
                "customer_id": "CLI-1",
                "category": " Eletrônicos ",
                "product": "Fone",
                "city": "São Paulo",
                "quantity": 2,
                "unit_price": 100.0,
                "status": "Concluído",
            },
            {
                "order_id": "PED-1",
                "order_date": "2025-01-10",
                "customer_id": "CLI-1",
                "category": "Eletrônicos",
                "product": "Fone",
                "city": "São Paulo",
                "quantity": 2,
                "unit_price": 100.0,
                "status": "concluido",
            },
            {
                "order_id": "PED-2",
                "order_date": "15/02/2025",
                "customer_id": "CLI-1",
                "category": "Moda",
                "product": "Tênis",
                "city": "Rio de Janeiro",
                "quantity": 1,
                "unit_price": 300.0,
                "status": "CONCLUIDO",
            },
            {
                "order_id": "PED-3",
                "order_date": "2025-02-20",
                "customer_id": "CLI-2",
                "category": "Moda",
                "product": "Camiseta",
                "city": "Curitiba",
                "quantity": 1,
                "unit_price": 100.0,
                "status": "Cancelado",
            },
            {
                "order_id": "PED-4",
                "order_date": "2025-03-05",
                "customer_id": "CLI-3",
                "category": "Eletrônicos",
                "product": "Mouse",
                "city": "São Paulo",
                "quantity": 1,
                "unit_price": 150.0,
                "status": "pendente",
            },
        ]
    )


def test_clean_and_csv_roundtrip(tmp_path: Path, raw_sample_df: pd.DataFrame) -> None:
    raw_path = tmp_path / "sales.csv"
    clean_path = tmp_path / "sales_clean.csv"
    raw_sample_df.to_csv(raw_path, index=False)

    saved_df = prepare_and_save_sales(raw_path=raw_path, clean_path=clean_path)
    assert len(saved_df) == 4
    assert "revenue" in saved_df.columns
    assert set(saved_df["status"].unique()) == {"concluido", "cancelado", "pendente"}

    # Confirma separador ';' e vírgula decimal no arquivo salvo
    raw_text = clean_path.read_text(encoding="utf-8")
    assert ";" in raw_text
    assert "200,0" in raw_text or "300,0" in raw_text

    loaded_df = load_clean_sales(clean_path=clean_path)
    assert len(loaded_df) == 4
    assert pd.api.types.is_datetime64_any_dtype(loaded_df["order_date"])
    assert loaded_df["revenue"].sum() == pytest.approx(750.0)


def test_metrics_calculations(raw_sample_df: pd.DataFrame) -> None:
    clean_df = clean_sales_dataframe(raw_sample_df)

    # Pedidos concluídos: PED-1 (200.0, CLI-1) e PED-2 (300.0, CLI-1)
    assert get_total_revenue(clean_df) == 500.0
    assert get_total_orders(clean_df) == 2
    assert get_average_ticket(clean_df) == 250.0
    assert get_unique_customers(clean_df) == 1
    assert get_average_revenue_per_customer(clean_df) == 500.0
    assert get_cancellation_rate(clean_df) == 25.0

    # Filtro por categoria
    assert get_total_revenue(clean_df, "Eletrônicos") == 200.0
    assert get_total_orders(clean_df, "Moda") == 1

    # Séries e rankings
    monthly = get_monthly_revenue(clean_df)
    assert list(monthly["month"]) == ["2025-01", "2025-02"]
    assert list(monthly["revenue"]) == [200.0, 300.0]

    top_cities = get_top_cities(clean_df, top_n=2)
    assert list(top_cities["city"]) == ["Rio de Janeiro", "São Paulo"]

    # Período
    period = get_revenue_by_period(clean_df, "2025-01-01", "2025-01-31")
    assert period["revenue"] == 200.0
    assert period["orders"] == 1


def test_tools_schema_and_execution(raw_sample_df: pd.DataFrame) -> None:
    clean_df = clean_sales_dataframe(raw_sample_df)
    tool_names = {t["function"]["name"] for t in TOOLS}
    assert {
        "get_total_revenue",
        "get_total_orders",
        "get_average_ticket",
        "get_unique_customers",
        "get_average_revenue_per_customer",
        "get_cancellation_rate",
        "get_monthly_revenue",
        "get_top_cities",
        "get_revenue_by_period",
    }.issubset(tool_names)

    res_rev = json.loads(execute_tool("get_total_revenue", {}, clean_df))
    assert res_rev["total_revenue_brl"] == 500.0

    res_period = json.loads(
        execute_tool(
            "get_revenue_by_period",
            json.dumps({"start_date": "2025-02-01", "end_date": "2025-02-28"}),
            clean_df,
        )
    )
    assert res_period["revenue"] == 300.0

    res_unknown = json.loads(execute_tool("inexistente", {}, clean_df))
    assert "error" in res_unknown


def test_agent_requires_api_key(monkeypatch: pytest.MonkeyPatch, raw_sample_df: pd.DataFrame) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    clean_df = clean_sales_dataframe(raw_sample_df)
    response = ask_data_pilot("Qual a receita total?", clean_df, api_key="")
    assert response.error is not None
    assert "OPENROUTER_API_KEY" in response.answer
