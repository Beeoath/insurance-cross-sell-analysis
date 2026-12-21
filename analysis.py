"""Run the cross-sell SQL analysis and export CSV tables to hasil/."""

from __future__ import annotations

import sys

import pandas as pd

from db import (
    DEFAULT_DATA_PATH,
    DEFAULT_MIN_SEGMENT,
    OUTPUT_DIR,
    build_findings_sentences,
    create_connection,
    get_category_values,
    get_null_summary,
    load_csv_data,
    load_customers_to_sqlite,
    run_sql_file_query,
)

ATTRIBUTE_QUERIES: tuple[tuple[str, str], ...] = (
    ("vehicle_damage", "Vehicle_Damage"),
    ("previously_insured", "Previously_Insured"),
    ("vehicle_age", "Vehicle_Age"),
    ("gender", "Gender"),
)


def print_section(title: str, df: pd.DataFrame | None = None) -> None:
    """Print a section heading and an optional DataFrame."""
    print(f"\n=== {title} ===")
    if df is not None:
        print(df.to_string(index=False))


def run_analysis(min_segment: int = DEFAULT_MIN_SEGMENT) -> None:
    """Load data, execute all SQL files, print results, and export CSVs."""
    pd.set_option("display.width", 140)
    pd.set_option("display.max_columns", 30)

    df = load_csv_data(DEFAULT_DATA_PATH)
    conn = create_connection()
    try:
        load_customers_to_sqlite(conn, df)
        params = {"min_segment": min_segment}

        quality = run_sql_file_query(
            conn, "01_data_quality.sql", "quality_summary"
        )
        duplicates = run_sql_file_query(
            conn, "01_data_quality.sql", "duplicate_rows"
        )
        null_summary = get_null_summary(df)
        categories = get_category_values(df)

        overview = run_sql_file_query(conn, "02_overview_age.sql", "overview")
        age_band = run_sql_file_query(conn, "02_overview_age.sql", "age_band")
        customers_powerbi = run_sql_file_query(
            conn, "02_overview_age.sql", "customers_powerbi"
        )
        premium_quartiles = run_sql_file_query(
            conn, "03_vehicle_premium.sql", "premium_quartile"
        )
        channels = run_sql_file_query(
            conn, "04_channel_ranking.sql", "channel_ranking", params=params
        )
        segments = run_sql_file_query(
            conn, "05_segmentation_lift.sql", "segmentation_lift", params=params
        )

        print_section("Ringkasan kualitas data", quality)
        print_section("Baris ganda (tanpa id)", duplicates)
        print_section("Nilai kosong per kolom", null_summary)
        print_section("Isi kolom kategori")
        for col, values in categories.items():
            print(f"{col} -> {values}")

        print_section("Gambaran umum", overview)
        print_section("Respons per kelompok usia", age_band)

        for query_name, label in ATTRIBUTE_QUERIES:
            attr_df = run_sql_file_query(
                conn, "03_vehicle_premium.sql", query_name
            )
            print_section(f"Respons per {label}", attr_df)

        print_section("Respons per kuartil premi", premium_quartiles)
        print_section("10 saluran penjualan teratas", channels.head(10))
        print_section("Segmentasi dan lift", segments)

        print_section("Ringkasan temuan")
        for sentence in build_findings_sentences(overview, segments):
            print(sentence)

        export_results(
            overview=overview,
            age_band=age_band,
            premium_quartiles=premium_quartiles,
            channels=channels,
            segments=segments,
            customers_powerbi=customers_powerbi,
        )
    finally:
        conn.close()


def export_results(
    overview: pd.DataFrame,
    age_band: pd.DataFrame,
    premium_quartiles: pd.DataFrame,
    channels: pd.DataFrame,
    segments: pd.DataFrame,
    customers_powerbi: pd.DataFrame,
) -> None:
    """Save computed analysis tables to CSV files inside hasil/."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    exports = {
        "overview.csv": overview,
        "respon_per_usia.csv": age_band,
        "respon_per_kuartil_premi.csv": premium_quartiles,
        "respon_per_saluran.csv": channels,
        "segmen_lift.csv": segments,
        "customers_powerbi.csv": customers_powerbi,
    }
    for filename, table in exports.items():
        table.to_csv(OUTPUT_DIR / filename, index=False)
    print(f"\nSelesai. File CSV disimpan di folder '{OUTPUT_DIR.name}/'.")


def main() -> int:
    """CLI entry point with clear error reporting."""
    try:
        run_analysis()
    except (FileNotFoundError, ValueError, KeyError, pd.errors.ParserError) as err:
        print(f"Gagal menjalankan analisis: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
