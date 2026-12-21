"""Shared database, SQL loader, and validation helpers."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any, BinaryIO

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
SQL_DIR = BASE_DIR / "sql"
DEFAULT_DATA_PATH = BASE_DIR / "data" / "train.csv"
OUTPUT_DIR = BASE_DIR / "hasil"
TABLE_NAME = "customers"
DEFAULT_MIN_SEGMENT = 1000
SCENARIO_MAX_CUSTOMERS_PCT = 30.0

REQUIRED_COLUMNS: tuple[str, ...] = (
    "id",
    "Gender",
    "Age",
    "Driving_License",
    "Region_Code",
    "Previously_Insured",
    "Vehicle_Age",
    "Vehicle_Damage",
    "Annual_Premium",
    "Policy_Sales_Channel",
    "Vintage",
    "Response",
)

CATEGORY_COLUMNS: tuple[str, ...] = (
    "Gender",
    "Vehicle_Age",
    "Vehicle_Damage",
    "Previously_Insured",
    "Driving_License",
    "Response",
)

_QUERY_HEADER_PATTERN = re.compile(r"^--\s*query:\s*([a-zA-Z0-9_]+)\s*$")


def load_csv_data(source: Path | BinaryIO) -> pd.DataFrame:
    """Load CSV data from a file path or stream and verify required columns."""
    if isinstance(source, Path) and not source.exists():
        raise FileNotFoundError(
            f"File data tidak ditemukan di: {source}. "
            "Letakkan train.csv di folder data/ atau unggah melalui dashboard."
        )

    df = pd.read_csv(source)
    if df.empty:
        raise ValueError("File CSV kosong dan tidak berisi baris data.")

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_columns:
        missing_text = ", ".join(missing_columns)
        raise ValueError(
            f"Kolom wajib tidak lengkap pada file CSV: {missing_text}."
        )
    return df


def create_connection(
    db_path: str = ":memory:",
    check_same_thread: bool = False,
) -> sqlite3.Connection:
    """Create a SQLite database connection."""
    return sqlite3.connect(db_path, check_same_thread=check_same_thread)


def load_customers_to_sqlite(
    conn: sqlite3.Connection,
    df: pd.DataFrame,
) -> None:
    """Write the customers DataFrame into the SQLite customers table."""
    df.to_sql(TABLE_NAME, conn, index=False, if_exists="replace")


def load_sql_queries(filename: str) -> dict[str, str]:
    """Parse named SQL statements from a file inside the sql/ directory."""
    sql_path = SQL_DIR / filename
    if not sql_path.exists():
        raise FileNotFoundError(f"File SQL tidak ditemukan: {sql_path}")

    content = sql_path.read_text(encoding="utf-8")
    queries: dict[str, str] = {}
    current_name: str | None = None
    buffer: list[str] = []

    for line in content.splitlines():
        match = _QUERY_HEADER_PATTERN.match(line.strip())
        if match:
            if current_name is not None:
                statement = "\n".join(buffer).strip().rstrip(";")
                if statement:
                    queries[current_name] = statement
            current_name = match.group(1)
            buffer = []
            continue
        if current_name is not None:
            buffer.append(line)

    if current_name is not None:
        statement = "\n".join(buffer).strip().rstrip(";")
        if statement:
            queries[current_name] = statement

    if not queries:
        stripped = content.strip().rstrip(";")
        if not stripped:
            raise ValueError(f"File SQL kosong: {sql_path}")
        queries["default"] = stripped

    return queries


def load_sql_query(filename: str, query_name: str | None = None) -> str:
    """Return a single SQL statement from a file in the sql/ directory."""
    queries = load_sql_queries(filename)
    if query_name is None:
        return next(iter(queries.values()))
    if query_name not in queries:
        available = ", ".join(queries.keys())
        raise KeyError(
            f"Query '{query_name}' tidak ditemukan di {filename}. "
            f"Tersedia: {available}."
        )
    return queries[query_name]


def execute_query(
    conn: sqlite3.Connection,
    query: str,
    params: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Execute a parameterized SQL query and return the result DataFrame."""
    return pd.read_sql_query(query, conn, params=params)


def run_sql_file_query(
    conn: sqlite3.Connection,
    filename: str,
    query_name: str | None = None,
    params: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Load a SQL query from sql/ and execute it against the connection."""
    query = load_sql_query(filename, query_name=query_name)
    return execute_query(conn, query, params=params)


def get_null_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Count missing values and percentages for each DataFrame column."""
    nulls = df.isna().sum().rename("jumlah_kosong").to_frame()
    nulls["persen"] = (nulls["jumlah_kosong"] / len(df) * 100).round(2)
    return nulls.reset_index(names="kolom")


def get_category_values(df: pd.DataFrame) -> dict[str, list[Any]]:
    """Collect sorted unique values for each categorical column."""
    return {
        col: sorted(df[col].dropna().unique().tolist())
        for col in CATEGORY_COLUMNS
    }


def format_int(value: float | int) -> str:
    """Format an integer with dot thousand separators for Indonesian copy."""
    return f"{int(round(value)):,}".replace(",", ".")


def format_decimal(value: float, digits: int = 2) -> str:
    """Format a decimal number with comma as decimal separator."""
    formatted = f"{float(value):,.{digits}f}"
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".")


def build_findings_sentences(
    overview: pd.DataFrame,
    segments: pd.DataFrame,
    max_customers_pct: float = SCENARIO_MAX_CUSTOMERS_PCT,
) -> list[str]:
    """Generate factual Indonesian summary sentences from query results."""
    total_customers = int(overview["nasabah"].iloc[0])
    avg_rate = float(overview["persen_tertarik"].iloc[0])
    sentences = [
        (
            f"Dari {format_int(total_customers)} nasabah, "
            f"{format_decimal(avg_rate, 2)}% tercatat tertarik membeli "
            "asuransi kendaraan."
        )
    ]

    if segments.empty:
        sentences.append(
            "Belum ada segmen yang memenuhi batas ukuran minimal saat ini. "
            "Turunkan ambang minimal segmen untuk melihat peringkat lift."
        )
        return sentences

    top = segments.iloc[0]
    damage_label = "ya" if str(top["Vehicle_Damage"]) == "Yes" else "tidak"
    insured_label = (
        "punya" if int(top["Previously_Insured"]) == 1 else "tidak punya"
    )
    sentences.append(
        f"Segmen paling responsif adalah usia {top['kelompok_usia']}, "
        f"riwayat kerusakan kendaraan {damage_label}, dan {insured_label} "
        f"asuransi kendaraan sebelumnya ({format_int(top['nasabah'])} nasabah)."
    )
    sentences.append(
        f"Tingkat ketertarikan di segmen ini mencapai "
        f"{format_decimal(top['persen_tertarik'], 2)}%, atau sekitar "
        f"{format_decimal(top['lift'], 2)} kali rata-rata seluruh nasabah."
    )

    scenario = segments[segments["cum_nasabah_pct"] <= max_customers_pct].tail(1)
    if not scenario.empty:
        chosen = scenario.iloc[0]
        sentences.append(
            f"Jika hanya {format_decimal(chosen['cum_nasabah_pct'], 1)}% "
            "nasabah teratas yang dihubungi berdasarkan urutan lift, sekitar "
            f"{format_decimal(chosen['cum_responden_pct'], 1)}% dari seluruh "
            "nasabah yang tertarik dapat terjangkau."
        )
    else:
        sentences.append(
            f"Segmen teratas sendiri mencakup "
            f"{format_decimal(top['cum_nasabah_pct'], 1)}% dari total nasabah "
            f"dan menjangkau {format_decimal(top['cum_responden_pct'], 1)}% "
            "responden yang tertarik."
        )
    return sentences
