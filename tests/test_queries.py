"""Lightweight tests verifying SQL query schemas and basic outputs."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db import (  # noqa: E402
    create_connection,
    load_csv_data,
    load_customers_to_sqlite,
    run_sql_file_query,
)


def make_sample_dataframe() -> pd.DataFrame:
    """Build a small deterministic dataset covering all required columns."""
    rows = [
        (1, "Male", 24, 1, 28.0, 0, "< 1 Year", "Yes", 25000.0, 152.0, 50, 1),
        (2, "Female", 27, 1, 28.0, 0, "< 1 Year", "Yes", 28000.0, 152.0, 90, 1),
        (3, "Male", 32, 1, 15.0, 0, "1-2 Year", "Yes", 32000.0, 26.0, 120, 1),
        (4, "Male", 38, 1, 15.0, 0, "1-2 Year", "Yes", 35000.0, 26.0, 140, 0),
        (5, "Female", 42, 1, 15.0, 1, "1-2 Year", "No", 40000.0, 152.0, 200, 0),
        (6, "Female", 46, 1, 8.0, 1, "1-2 Year", "No", 42000.0, 152.0, 210, 0),
        (7, "Male", 53, 1, 8.0, 0, "> 2 Years", "Yes", 48000.0, 26.0, 250, 1),
        (8, "Male", 58, 1, 8.0, 1, "> 2 Years", "No", 52000.0, 26.0, 280, 0),
        (9, "Female", 29, 1, 28.0, 0, "< 1 Year", "Yes", 29000.0, 152.0, 60, 0),
        # Duplicate attributes with distinct id to verify duplicate detection.
        (10, "Female", 29, 1, 28.0, 0, "< 1 Year", "Yes", 29000.0, 152.0, 60, 0),
        (11, "Male", 34, 1, 15.0, 1, "1-2 Year", "No", 37000.0, 152.0, 175, 0),
        (12, "Female", 51, 1, 8.0, 0, "> 2 Years", "Yes", 49000.0, 26.0, 240, 0),
    ]
    columns = [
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
    ]
    return pd.DataFrame(rows, columns=columns)


def test_all_sql_queries_return_expected_columns_and_rows() -> None:
    """Execute every SQL query file against a small SQLite table."""
    df = make_sample_dataframe()
    conn = create_connection()
    try:
        load_customers_to_sqlite(conn, df)
        params = {"min_segment": 2}

        quality = run_sql_file_query(
            conn, "01_data_quality.sql", "quality_summary"
        )
        assert list(quality.columns) == [
            "total_baris",
            "id_unik",
            "usia_min",
            "usia_maks",
            "premi_min",
            "premi_maks",
        ]
        assert int(quality["total_baris"].iloc[0]) == len(df)
        assert int(quality["id_unik"].iloc[0]) == len(df)

        duplicates = run_sql_file_query(
            conn, "01_data_quality.sql", "duplicate_rows"
        )
        assert list(duplicates.columns) == [
            "kelompok_ganda",
            "baris_kelebihan",
        ]
        assert int(duplicates["kelompok_ganda"].iloc[0]) == 1
        assert int(duplicates["baris_kelebihan"].iloc[0]) == 1

        overview = run_sql_file_query(conn, "02_overview_age.sql", "overview")
        assert list(overview.columns) == [
            "nasabah",
            "tertarik",
            "persen_tertarik",
            "rata_rata_premi",
        ]
        assert int(overview["nasabah"].iloc[0]) == len(df)
        assert int(overview["tertarik"].iloc[0]) == 4

        age_band = run_sql_file_query(conn, "02_overview_age.sql", "age_band")
        assert list(age_band.columns) == [
            "kelompok_usia",
            "nasabah",
            "persen_tertarik",
        ]
        assert len(age_band) == 5

        for query_name, column in (
            ("vehicle_damage", "Vehicle_Damage"),
            ("previously_insured", "Previously_Insured"),
            ("vehicle_age", "Vehicle_Age"),
            ("gender", "Gender"),
        ):
            attr = run_sql_file_query(
                conn, "03_vehicle_premium.sql", query_name
            )
            assert list(attr.columns) == [column, "nasabah", "persen_tertarik"]
            assert len(attr) >= 2

        premium = run_sql_file_query(
            conn, "03_vehicle_premium.sql", "premium_quartile"
        )
        assert list(premium.columns) == [
            "kuartil_premi",
            "premi_terendah",
            "premi_tertinggi",
            "persen_tertarik",
        ]
        assert len(premium) == 4

        channels = run_sql_file_query(
            conn, "04_channel_ranking.sql", "channel_ranking", params=params
        )
        assert list(channels.columns) == [
            "saluran",
            "nasabah",
            "persen_tertarik",
            "peringkat",
        ]
        assert len(channels) == 2

        segments = run_sql_file_query(
            conn, "05_segmentation_lift.sql", "segmentation_lift", params=params
        )
        assert list(segments.columns) == [
            "kelompok_usia",
            "Vehicle_Damage",
            "Previously_Insured",
            "nasabah",
            "tertarik",
            "persen_tertarik",
            "lift",
            "cum_responden_pct",
            "cum_nasabah_pct",
        ]
        assert len(segments) >= 2
        assert segments["cum_responden_pct"].is_monotonic_increasing
    finally:
        conn.close()


def test_load_csv_data_validation(tmp_path: Path) -> None:
    """Validate clear errors when CSV is missing or columns are incomplete."""
    missing = tmp_path / "tidak_ada.csv"
    with pytest.raises(FileNotFoundError):
        load_csv_data(missing)

    invalid_csv = tmp_path / "rusak.csv"
    invalid_csv.write_text("id,Age\n1,30\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Kolom wajib tidak lengkap"):
        load_csv_data(invalid_csv)
