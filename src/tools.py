"""Definição das ferramentas (Function Calling) e executor para o agente."""

from __future__ import annotations

import json
from typing import Any
import pandas as pd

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


TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_total_revenue",
            "description": (
                "Retorna a receita total (em reais) considerando apenas pedidos concluídos. "
                "Opcionalmente filtra por uma categoria de produto."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Nome da categoria (ex: 'Eletrônicos', 'Moda'). Omita para todas.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_total_orders",
            "description": (
                "Retorna a quantidade total de pedidos concluídos. "
                "Opcionalmente filtra por categoria."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Nome da categoria. Omita para todas.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_average_ticket",
            "description": (
                "Retorna o ticket médio por pedido concluído (receita total / total de pedidos). "
                "Opcionalmente filtra por categoria."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Nome da categoria. Omita para todas.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_unique_customers",
            "description": (
                "Retorna o número de clientes únicos que realizaram pedidos concluídos. "
                "Opcionalmente filtra por categoria."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Nome da categoria. Omita para todas.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_average_revenue_per_customer",
            "description": (
                "Retorna a receita média por cliente único (receita total / clientes únicos) "
                "considerando apenas pedidos concluídos. Use quando perguntarem quanto cada "
                "cliente gasta em média ou receita média por cliente."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Nome da categoria. Omita para todas.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_cancellation_rate",
            "description": (
                "Retorna a taxa de cancelamento (%) comparando pedidos cancelados com o total "
                "de pedidos. Opcionalmente filtra por categoria."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Nome da categoria. Omita para todas.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_monthly_revenue",
            "description": (
                "Retorna a série mensal de receita e quantidade de pedidos concluídos (mês a mês). "
                "Use para perguntas sobre evolução mensal, melhor mês ou pior mês."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Nome da categoria. Omita para todas.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_top_cities",
            "description": (
                "Retorna o ranking das cidades que mais vendem (maior receita em pedidos concluídos). "
                "Por padrão retorna as 5 primeiras cidades."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "top_n": {
                        "type": "integer",
                        "description": "Quantidade de cidades no ranking (padrão: 5).",
                    },
                    "category": {
                        "type": "string",
                        "description": "Nome da categoria. Omita para todas.",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_revenue_by_period",
            "description": (
                "Calcula receita, total de pedidos, clientes únicos e ticket médio de pedidos "
                "concluídos em um intervalo específico de datas (start_date até end_date). "
                "Use sempre que o usuário especificar datas ou um período (ex: primeiro trimestre, "
                "entre janeiro e março de 2025)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "Data inicial no formato YYYY-MM-DD (ex: '2025-01-01').",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "Data final no formato YYYY-MM-DD (ex: '2025-03-31').",
                    },
                    "category": {
                        "type": "string",
                        "description": "Nome da categoria. Omita para todas.",
                    },
                },
                "required": ["start_date", "end_date"],
            },
        },
    },
]


def execute_tool(tool_name: str, arguments: dict[str, Any] | str, df: pd.DataFrame) -> str:
    """Executa a ferramenta pedida pelo modelo e retorna o resultado serializado em JSON."""
    if isinstance(arguments, str):
        try:
            args = json.loads(arguments) if arguments.strip() else {}
        except json.JSONDecodeError:
            args = {}
    else:
        args = arguments or {}

    category = args.get("category")

    if tool_name == "get_total_revenue":
        result = {"category": category or "Todas", "total_revenue_brl": get_total_revenue(df, category)}
    elif tool_name == "get_total_orders":
        result = {"category": category or "Todas", "total_orders": get_total_orders(df, category)}
    elif tool_name == "get_average_ticket":
        result = {"category": category or "Todas", "average_ticket_brl": get_average_ticket(df, category)}
    elif tool_name == "get_unique_customers":
        result = {"category": category or "Todas", "unique_customers": get_unique_customers(df, category)}
    elif tool_name == "get_average_revenue_per_customer":
        result = {
            "category": category or "Todas",
            "average_revenue_per_customer_brl": get_average_revenue_per_customer(df, category),
        }
    elif tool_name == "get_cancellation_rate":
        result = {
            "category": category or "Todas",
            "cancellation_rate_percent": get_cancellation_rate(df, category),
        }
    elif tool_name == "get_monthly_revenue":
        monthly_df = get_monthly_revenue(df, category)
        result = {
            "category": category or "Todas",
            "monthly_revenue": monthly_df.to_dict(orient="records"),
        }
    elif tool_name == "get_top_cities":
        top_n = int(args.get("top_n", 5))
        cities_df = get_top_cities(df, top_n=top_n, category=category)
        result = {
            "category": category or "Todas",
            "top_n": top_n,
            "top_cities": cities_df.to_dict(orient="records"),
        }
    elif tool_name == "get_revenue_by_period":
        result = get_revenue_by_period(
            df,
            start_date=str(args.get("start_date", "")),
            end_date=str(args.get("end_date", "")),
            category=category,
        )
    else:
        result = {"error": f"Ferramenta desconhecida: {tool_name}"}

    return json.dumps(result, ensure_ascii=False)
