"""Camada do agente conversacional conectado ao OpenRouter (sem framework)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

from dotenv import load_dotenv
from openai import APIError, OpenAI
import pandas as pd

from src.tools import TOOLS, execute_tool


load_dotenv()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openrouter/free"

SYSTEM_PROMPT = """Você é o Data Pilot, um analista de dados de vendas que responde em português do Brasil.

Regras obrigatórias:
1. O Python calcula, você apenas explica. NUNCA invente, estime ou faça contas de cabeça.
2. Sempre use as ferramentas disponíveis para buscar os números reais antes de responder.
3. Se o usuário perguntar sobre um período de datas específico, use `get_revenue_by_period`.
4. Se o usuário perguntar sobre cidades que mais vendem, use `get_top_cities`.
5. Se o usuário perguntar sobre gasto médio por cliente ou receita média por cliente, use `get_average_revenue_per_customer`.
6. Formate valores monetários em reais (ex: R$ 1.234,56) e percentuais com 2 casas decimais.
7. Seja claro, direto e cite apenas os dados retornados pelas ferramentas.
"""


@dataclass
class AgentResponse:
    """Resposta estruturada do agente para exibição na interface."""

    answer: str
    tools_used: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None


def get_openrouter_client(api_key: str | None = None) -> OpenAI:
    """Cria o cliente OpenAI apontando para a API do OpenRouter."""
    key = (api_key or os.getenv("OPENROUTER_API_KEY", "")).strip()
    if not key or key == "sua_chave_openrouter_aqui":
        raise ValueError(
            "Chave da API OpenRouter não configurada. "
            "Copie `.env.example` para `.env` e preencha `OPENROUTER_API_KEY`."
        )
    return OpenAI(base_url=OPENROUTER_BASE_URL, api_key=key)


def ask_data_pilot(
    question: str,
    df: pd.DataFrame,
    history: list[dict[str, str]] | None = None,
    model: str | None = None,
    api_key: str | None = None,
    max_tool_rounds: int = 5,
) -> AgentResponse:
    """Envia a pergunta ao modelo com as ferramentas e executa as chamadas solicitadas."""
    try:
        client = get_openrouter_client(api_key=api_key)
    except ValueError as exc:
        return AgentResponse(answer=str(exc), error=str(exc))

    selected_model = (model or os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL)).strip() or DEFAULT_MODEL

    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        for msg in history[-6:]:
            if msg.get("role") in {"user", "assistant"} and msg.get("content"):
                messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": question})
    tools_used: list[dict[str, Any]] = []

    try:
        for _ in range(max_tool_rounds):
            completion = client.chat.completions.create(
                model=selected_model,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                temperature=0.1,
            )

            message = completion.choices[0].message
            tool_calls = getattr(message, "tool_calls", None)

            if not tool_calls:
                content = message.content or "Não recebi uma resposta em texto do modelo."
                return AgentResponse(answer=content, tools_used=tools_used)

            messages.append(
                {
                    "role": "assistant",
                    "content": message.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in tool_calls
                    ],
                }
            )

            for tc in tool_calls:
                tool_output = execute_tool(tc.function.name, tc.function.arguments, df)
                tools_used.append(
                    {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                        "result": tool_output,
                    }
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": tool_output,
                    }
                )

        return AgentResponse(
            answer="Atingi o limite de chamadas de ferramentas sem finalizar a resposta.",
            tools_used=tools_used,
            error="max_tool_rounds_exceeded",
        )
    except APIError as exc:
        friendly = (
            "Não foi possível obter resposta do OpenRouter no momento "
            "(modelos gratuitos podem sofrer limite de uso ou instabilidade). "
            f"Detalhe: {exc}"
        )
        return AgentResponse(answer=friendly, tools_used=tools_used, error=str(exc))
    except Exception as exc:  # pragma: no cover - fallback defensivo para UI
        friendly = f"Ocorreu um erro inesperado ao consultar o agente: {exc}"
        return AgentResponse(answer=friendly, tools_used=tools_used, error=str(exc))
