"""Camada de preparação e limpeza dos dados de vendas."""

from pathlib import Path
import unicodedata
import pandas as pd


RAW_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "raw.csv"
FALLBACK_RAW_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "sales.csv"
CLEAN_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "processed" / "sales_clean.csv"

COLUMN_ALIASES = {
    "pedido_id": "order_id",
    "data": "order_date",
    "produto": "product",
    "categoria": "category",
    "cliente_id": "customer_id",
    "cidade": "city",
    "canal": "channel",
    "quantidade": "quantity",
    "preco_unitario": "unit_price",
    "status": "status",
}


def _normalize_text(value: str) -> str:
    """Remove acentos, espaços extras e converte para minúsculas."""
    if pd.isna(value):
        return ""
    text = str(value).strip().lower()
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def clean_sales_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Limpa e padroniza o DataFrame bruto de vendas.

    Etapas:
    1. Normaliza nomes de colunas (suporta cabeçalho em português ou inglês).
    2. Remove espaços extras de textos e padroniza `status` (`concluido`, `cancelado`, `pendente`).
    3. Converte `order_date` para datetime e descarta datas inválidas.
    4. Garante tipos numéricos em `quantity` e `unit_price`, remove duplicados e calcula `revenue`.
    """
    cleaned = df.copy()
    cleaned.columns = [str(col).strip() for col in cleaned.columns]
    cleaned = cleaned.rename(columns={k: v for k, v in COLUMN_ALIASES.items() if k in cleaned.columns})

    # Padroniza strings antes de remover duplicados para pegar duplicatas com espaços extras
    for col in ["order_id", "customer_id", "category", "product", "city", "channel"]:
        if col in cleaned.columns:
            cleaned[col] = cleaned[col].astype(str).str.strip()

    cleaned["status"] = cleaned["status"].apply(_normalize_text)
    status_map = {
        "concluido": "concluido",
        "concluidos": "concluido",
        "finalizado": "concluido",
        "cancelado": "cancelado",
        "pendente": "pendente",
    }
    cleaned["status"] = cleaned["status"].map(lambda s: status_map.get(s, s))

    raw_dates = cleaned["order_date"].astype(str).str.strip()
    parsed_iso = pd.to_datetime(raw_dates, format="%Y-%m-%d", errors="coerce")
    parsed_br = pd.to_datetime(raw_dates, format="%d/%m/%Y", errors="coerce")
    parsed_fallback = pd.to_datetime(raw_dates, format="mixed", dayfirst=True, errors="coerce")
    cleaned["order_date"] = parsed_iso.fillna(parsed_br).fillna(parsed_fallback)
    cleaned = cleaned.dropna(subset=["order_date"])

    cleaned["quantity"] = pd.to_numeric(cleaned["quantity"], errors="coerce").fillna(0).astype(int)
    cleaned["unit_price"] = pd.to_numeric(cleaned["unit_price"], errors="coerce").fillna(0.0)

    cleaned = cleaned.drop_duplicates(subset=["order_id"], keep="first").reset_index(drop=True)
    cleaned["revenue"] = (cleaned["quantity"] * cleaned["unit_price"]).round(2)

    return cleaned.sort_values("order_date").reset_index(drop=True)


def prepare_and_save_sales(
    raw_path: Path = RAW_DATA_PATH,
    clean_path: Path = CLEAN_DATA_PATH,
) -> pd.DataFrame:
    """Lê o CSV bruto, aplica limpeza e salva com ';' como separador e ',' como decimal."""
    source_path = raw_path
    if not source_path.exists() and FALLBACK_RAW_PATH.exists():
        source_path = FALLBACK_RAW_PATH

    raw_df = pd.read_csv(source_path)
    clean_df = clean_sales_dataframe(raw_df)

    clean_path.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(clean_path, index=False, sep=";", decimal=",", encoding="utf-8")
    return clean_df


def load_clean_sales(clean_path: Path = CLEAN_DATA_PATH) -> pd.DataFrame:
    """Carrega o CSV limpo usando ';' como separador e ',' como decimal."""
    if not clean_path.exists():
        return prepare_and_save_sales(clean_path=clean_path)

    return pd.read_csv(
        clean_path,
        sep=";",
        decimal=",",
        parse_dates=["order_date"],
        encoding="utf-8",
    )


if __name__ == "__main__":
    df_result = prepare_and_save_sales()
    print(f"Dados limpos salvos em {CLEAN_DATA_PATH} ({len(df_result)} registros).")
