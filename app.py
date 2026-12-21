"""Streamlit dashboard for Health Insurance Cross-Sell SQL analysis."""

from __future__ import annotations

import html
import sqlite3
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from db import (
    DEFAULT_DATA_PATH,
    DEFAULT_MIN_SEGMENT,
    build_findings_sentences,
    create_connection,
    format_decimal,
    format_int,
    get_category_values,
    get_null_summary,
    load_csv_data,
    load_customers_to_sqlite,
    run_sql_file_query,
)

COLOR_BG = "#0b1220"
COLOR_PANEL = "#121a2e"
COLOR_BORDER = "#1f2a44"
COLOR_TEXT = "#e8ecf4"
COLOR_TEXT_MUTED = "#8b97ae"
COLOR_ACCENT = "#f5a524"
COLOR_SECONDARY = "#8b97ae"
COLOR_REFERENCE = "#6b7794"

MIN_SEGMENT_LIMIT = 100
MAX_SEGMENT_LIMIT = 5000
SEGMENT_STEP = 100
MIN_TOP_SEGMENTS = 3
MAX_TOP_SEGMENTS = 12
DEFAULT_TOP_SEGMENTS = 8
MAX_CHANNELS_CHART = 15

ATTRIBUTE_SPECS: tuple[tuple[str, str, str], ...] = (
    ("vehicle_damage", "Vehicle_Damage", "Riwayat kerusakan kendaraan"),
    ("previously_insured", "Previously_Insured", "Asuransi sebelumnya"),
    ("vehicle_age", "Vehicle_Age", "Usia kendaraan"),
    ("gender", "Gender", "Jenis kelamin"),
)

CUSTOM_CSS = f"""
<style>
  .stApp {{
    background-color: {COLOR_BG};
    color: {COLOR_TEXT};
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
      "Helvetica Neue", Arial, sans-serif;
  }}
  header[data-testid="stHeader"] {{
    background-color: {COLOR_BG};
    border-bottom: 1px solid {COLOR_BORDER};
  }}
  section[data-testid="stSidebar"] {{
    background-color: {COLOR_PANEL};
    border-right: 1px solid {COLOR_BORDER};
  }}
  section[data-testid="stSidebar"] .stMarkdown,
  section[data-testid="stSidebar"] label,
  section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{
    color: {COLOR_TEXT};
  }}
  section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
    color: {COLOR_TEXT_MUTED};
  }}
  div[data-testid="stSlider"] [data-testid="stTickBarMin"],
  div[data-testid="stSlider"] [data-testid="stTickBarMax"] {{
    color: {COLOR_TEXT_MUTED};
  }}
  div[data-testid="stSlider"] [data-testid="stThumbValue"] {{
    color: {COLOR_ACCENT};
  }}
  div[data-testid="stSlider"] [data-baseweb="slider"] > div > div {{
    background-color: {COLOR_BORDER};
  }}
  div[data-testid="stSlider"] [role="slider"] {{
    background-color: {COLOR_ACCENT};
    border-color: {COLOR_ACCENT};
    box-shadow: none;
  }}
  .page-header {{
    padding-bottom: 0.85rem;
    border-bottom: 1px solid {COLOR_BORDER};
    margin-bottom: 1.25rem;
  }}
  .page-title {{
    margin: 0;
    font-size: 1.75rem;
    font-weight: 700;
    color: {COLOR_TEXT};
    letter-spacing: -0.02em;
  }}
  .page-subtitle {{
    margin: 0.35rem 0 0 0;
    font-size: 0.95rem;
    color: {COLOR_TEXT_MUTED};
  }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.9rem;
    margin-bottom: 1rem;
  }}
  .kpi-card {{
    background-color: {COLOR_PANEL};
    border: 1px solid {COLOR_BORDER};
    border-radius: 8px;
    padding: 0.95rem 1.05rem;
    box-shadow: none;
  }}
  .kpi-label {{
    font-size: 0.78rem;
    font-weight: 500;
    color: {COLOR_TEXT_MUTED};
    margin-bottom: 0.35rem;
  }}
  .kpi-value {{
    font-size: 1.55rem;
    font-weight: 700;
    color: {COLOR_TEXT};
    line-height: 1.2;
  }}
  .kpi-value.accent {{
    color: {COLOR_ACCENT};
  }}
  .findings-box {{
    background-color: {COLOR_PANEL};
    border: 1px solid {COLOR_BORDER};
    border-left: 3px solid {COLOR_ACCENT};
    border-radius: 8px;
    padding: 1rem 1.15rem;
    margin-bottom: 1.25rem;
    box-shadow: none;
  }}
  .findings-title {{
    font-size: 0.85rem;
    font-weight: 700;
    color: {COLOR_TEXT};
    margin: 0 0 0.45rem 0;
  }}
  .findings-text {{
    margin: 0;
    font-size: 0.92rem;
    line-height: 1.55;
    color: {COLOR_TEXT};
  }}
  .tab-intro {{
    font-size: 0.92rem;
    color: {COLOR_TEXT_MUTED};
    margin: 0.25rem 0 1rem 0;
    line-height: 1.5;
  }}
  .stTabs [data-baseweb="tab-list"] {{
    gap: 0.75rem;
    border-bottom: 1px solid {COLOR_BORDER};
  }}
  .stTabs [data-baseweb="tab"] {{
    color: {COLOR_TEXT_MUTED};
    font-weight: 500;
    padding: 0.5rem 0.25rem;
    border-bottom: 2px solid transparent;
    background-color: transparent;
  }}
  .stTabs [data-baseweb="tab"]:hover {{
    color: {COLOR_TEXT};
  }}
  .stTabs [aria-selected="true"] {{
    color: {COLOR_ACCENT} !important;
    border-bottom: 2px solid {COLOR_ACCENT} !important;
  }}
  .stTabs [data-baseweb="tab-highlight"] {{
    background-color: {COLOR_ACCENT};
  }}
  div[data-testid="stExpander"] {{
    background-color: {COLOR_PANEL};
    border: 1px solid {COLOR_BORDER};
    border-radius: 8px;
    box-shadow: none;
  }}
  div[data-testid="stExpander"] summary {{
    color: {COLOR_TEXT};
  }}
  div[data-testid="stExpander"] summary:hover {{
    color: {COLOR_ACCENT};
  }}
  div[data-testid="stExpanderDetails"] {{
    background-color: {COLOR_PANEL};
    color: {COLOR_TEXT};
    border-top: 1px solid {COLOR_BORDER};
  }}
  div[data-testid="stDataFrame"] {{
    border: 1px solid {COLOR_BORDER};
    border-radius: 8px;
    overflow: hidden;
  }}
  div[data-testid="stDownloadButton"] button,
  div[data-testid="stFileUploader"] button {{
    background-color: {COLOR_PANEL};
    color: {COLOR_TEXT};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    box-shadow: none;
  }}
  div[data-testid="stDownloadButton"] button:hover,
  div[data-testid="stFileUploader"] button:hover {{
    border-color: {COLOR_ACCENT};
    color: {COLOR_ACCENT};
    background-color: {COLOR_PANEL};
  }}
  div[data-testid="stFileUploaderDropzone"] {{
    background-color: {COLOR_PANEL};
    border: 1px dashed {COLOR_BORDER};
    border-radius: 8px;
    color: {COLOR_TEXT};
  }}
  div[data-testid="stFileUploaderDropzone"] small {{
    color: {COLOR_TEXT_MUTED};
  }}
  @media (max-width: 768px) {{
    .kpi-grid {{
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 0.65rem;
    }}
    .kpi-card {{
      padding: 0.8rem 0.85rem;
    }}
    .kpi-value {{
      font-size: 1.25rem;
    }}
    .page-title {{
      font-size: 1.35rem;
    }}
    .findings-box {{
      padding: 0.85rem 0.95rem;
    }}
    .stTabs [data-baseweb="tab-list"] {{
      gap: 0.45rem;
      overflow-x: auto;
    }}
  }}
</style>
"""


def apply_styles() -> None:
    """Inject flat dark-navy CSS with amber accents into the Streamlit page."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def style_plotly_figure(
    fig: go.Figure,
    title: str,
    x_title: str = "",
    y_title: str = "",
    height: int = 340,
) -> go.Figure:
    """Apply consistent dark, transparent styling to Plotly figures."""
    fig.update_layout(
        template="plotly_dark",
        title={"text": title, "font": {"size": 14, "color": COLOR_TEXT}},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": COLOR_TEXT, "size": 12},
        height=height,
        margin={"l": 16, "r": 16, "t": 44, "b": 28},
        xaxis={
            "title": x_title,
            "gridcolor": COLOR_BORDER,
            "zerolinecolor": COLOR_BORDER,
            "linecolor": COLOR_BORDER,
            "tickfont": {"color": COLOR_TEXT_MUTED},
            "title_font": {"color": COLOR_TEXT_MUTED},
        },
        yaxis={
            "title": y_title,
            "gridcolor": COLOR_BORDER,
            "zerolinecolor": COLOR_BORDER,
            "linecolor": COLOR_BORDER,
            "tickfont": {"color": COLOR_TEXT_MUTED},
            "title_font": {"color": COLOR_TEXT_MUTED},
        },
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1,
            "bgcolor": "rgba(0,0,0,0)",
            "font": {"color": COLOR_TEXT_MUTED},
        },
        hoverlabel={
            "bgcolor": COLOR_PANEL,
            "bordercolor": COLOR_BORDER,
            "font": {"color": COLOR_TEXT},
        },
    )
    return fig


@st.cache_resource
def get_database_connection(
    cache_key: str,
    _df: pd.DataFrame,
) -> sqlite3.Connection:
    """Create a cached in-memory SQLite connection loaded with customer data."""
    _ = cache_key
    conn = create_connection(db_path=":memory:", check_same_thread=False)
    load_customers_to_sqlite(conn, _df)
    return conn


@st.cache_data
def cached_sql_query(
    cache_key: str,
    _conn: sqlite3.Connection,
    filename: str,
    query_name: str,
    min_segment: int | None = None,
) -> pd.DataFrame:
    """Run and cache a named SQL query from the sql/ directory."""
    _ = cache_key
    params = {"min_segment": min_segment} if min_segment is not None else None
    return run_sql_file_query(_conn, filename, query_name, params=params)


def load_dataset_source() -> tuple[str, pd.DataFrame] | None:
    """Read data/train.csv or prompt the user with a file uploader."""
    if DEFAULT_DATA_PATH.exists():
        try:
            stat = DEFAULT_DATA_PATH.stat()
            cache_key = f"local:{stat.st_mtime_ns}:{stat.st_size}"
            df = load_csv_data(DEFAULT_DATA_PATH)
            return cache_key, df
        except (ValueError, pd.errors.ParserError) as err:
            st.error(
                f"Gagal membaca `data/{DEFAULT_DATA_PATH.name}`: {err}. "
                "Anda dapat mengunggah file yang valid di bawah ini."
            )
    else:
        st.error(
            "File `data/train.csv` tidak ditemukan. "
            "Unggah file dataset Health Insurance Cross Sell Prediction "
            "di bawah ini untuk menampilkan dashboard."
        )

    uploaded = st.file_uploader(
        "Unggah train.csv",
        type=["csv"],
        help="File harus berisi kolom sesuai dataset Kaggle.",
    )
    if uploaded is None:
        return None

    try:
        df = load_csv_data(uploaded)
    except (ValueError, pd.errors.ParserError) as err:
        st.error(f"File yang diunggah tidak sesuai: {err}")
        return None

    cache_key = f"upload:{uploaded.name}:{uploaded.size}"
    return cache_key, df


def render_sidebar() -> tuple[int, int]:
    """Render sidebar filter sliders and return selected parameters."""
    with st.sidebar:
        st.subheader("Pengaturan tampilan")
        min_segment = st.slider(
            "Ukuran minimal segmen & saluran",
            min_value=MIN_SEGMENT_LIMIT,
            max_value=MAX_SEGMENT_LIMIT,
            value=DEFAULT_MIN_SEGMENT,
            step=SEGMENT_STEP,
            help="Menyaring segmen dan saluran dengan jumlah nasabah kecil.",
        )
        top_n = st.slider(
            "Jumlah segmen teratas",
            min_value=MIN_TOP_SEGMENTS,
            max_value=MAX_TOP_SEGMENTS,
            value=DEFAULT_TOP_SEGMENTS,
            step=1,
            help="Mengatur banyaknya baris pada grafik lift segmen.",
        )
        st.caption(
            "Seluruh angka dihitung langsung dari query SQLite "
            "di folder sql/."
        )
    return min_segment, top_n


def render_kpi(overview: pd.DataFrame, segments: pd.DataFrame) -> None:
    """Render four flat KPI cards for the headline metrics."""
    total_customers = int(overview["nasabah"].iloc[0])
    pct_interested = float(overview["persen_tertarik"].iloc[0])
    avg_premium = float(overview["rata_rata_premi"].iloc[0])
    top_lift_text = (
        f"{format_decimal(segments['lift'].iloc[0], 2)}x"
        if not segments.empty
        else "-"
    )

    cards = (
        ("Jumlah nasabah", format_int(total_customers), False),
        ("Persen tertarik", f"{format_decimal(pct_interested, 2)}%", True),
        ("Rata-rata premi", format_int(avg_premium), False),
        ("Lift segmen teratas", top_lift_text, True),
    )
    items_html = "".join(
        (
            '<div class="kpi-card">'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value{" accent" if is_accent else ""}">'
            f"{value}</div>"
            "</div>"
        )
        for label, value, is_accent in cards
    )
    st.markdown(f'<div class="kpi-grid">{items_html}</div>', unsafe_allow_html=True)


def render_findings_box(overview: pd.DataFrame, segments: pd.DataFrame) -> None:
    """Render the automated summary box from computed metrics."""
    sentences = build_findings_sentences(overview, segments)
    body = html.escape(" ".join(sentences))
    st.markdown(
        (
            '<div class="findings-box">'
            '<p class="findings-title">Ringkasan temuan</p>'
            f'<p class="findings-text">{body}</p>'
            "</div>"
        ),
        unsafe_allow_html=True,
    )


def render_attribute_response_block(
    df: pd.DataFrame,
    column: str,
    label: str,
    avg_response: float,
) -> None:
    """Render a reusable response chart and table for a single attribute."""
    plot_df = df.copy()
    plot_df[column] = plot_df[column].astype(str)

    st.markdown(f"**{label}**")
    fig = px.bar(
        plot_df,
        x=column,
        y="persen_tertarik",
        color_discrete_sequence=[COLOR_ACCENT],
        labels={column: label, "persen_tertarik": "Tertarik (%)"},
    )
    fig.add_hline(
        y=avg_response,
        line_dash="dash",
        line_color=COLOR_REFERENCE,
        line_width=1.5,
        annotation_text=f"Rata-rata {format_decimal(avg_response, 2)}%",
        annotation_position="top right",
        annotation_font={"color": COLOR_TEXT_MUTED, "size": 11},
    )
    style_plotly_figure(fig, "", x_title="", y_title="Tertarik (%)", height=250)
    st.plotly_chart(fig, width="stretch")
    st.dataframe(df, hide_index=True, width="stretch")


def render_summary_tab(
    avg_response: float,
    age_band: pd.DataFrame,
    attribute_tables: list[tuple[str, str, pd.DataFrame]],
    premium_quartiles: pd.DataFrame,
) -> None:
    """Render the overview tab with age, vehicle/profile, and premium charts."""
    st.markdown(
        '<p class="tab-intro">Tab ini membandingkan persentase nasabah '
        "yang tertarik pada tiap kelompok usia, karakteristik kendaraan, "
        "dan tingkat premi tahunan. Garis putus-putus menunjukkan rata-rata "
        "seluruh nasabah sebagai pembanding.</p>",
        unsafe_allow_html=True,
    )

    col_age, col_prem = st.columns(2)
    with col_age:
        fig_age = px.bar(
            age_band,
            x="kelompok_usia",
            y="persen_tertarik",
            color_discrete_sequence=[COLOR_ACCENT],
            labels={
                "kelompok_usia": "Kelompok usia",
                "persen_tertarik": "Tertarik (%)",
            },
        )
        fig_age.add_hline(
            y=avg_response,
            line_dash="dash",
            line_color=COLOR_REFERENCE,
            line_width=1.5,
            annotation_text=f"Rata-rata {format_decimal(avg_response, 2)}%",
            annotation_position="top right",
            annotation_font={"color": COLOR_TEXT_MUTED, "size": 11},
        )
        style_plotly_figure(
            fig_age,
            "Persen tertarik per kelompok usia",
            x_title="Kelompok usia",
            y_title="Tertarik (%)",
        )
        st.plotly_chart(fig_age, width="stretch")

    with col_prem:
        prem_plot = premium_quartiles.copy()
        prem_plot["kuartil_label"] = "Q" + prem_plot["kuartil_premi"].astype(str)
        fig_prem = px.bar(
            prem_plot,
            x="kuartil_label",
            y="persen_tertarik",
            color_discrete_sequence=[COLOR_SECONDARY],
            labels={
                "kuartil_label": "Kuartil premi",
                "persen_tertarik": "Tertarik (%)",
            },
        )
        fig_prem.add_hline(
            y=avg_response,
            line_dash="dash",
            line_color=COLOR_REFERENCE,
            line_width=1.5,
            annotation_text=f"Rata-rata {format_decimal(avg_response, 2)}%",
            annotation_position="top right",
            annotation_font={"color": COLOR_TEXT_MUTED, "size": 11},
        )
        style_plotly_figure(
            fig_prem,
            "Persen tertarik per kuartil premi (NTILE 4)",
            x_title="Kuartil premi",
            y_title="Tertarik (%)",
        )
        st.plotly_chart(fig_prem, width="stretch")

    st.dataframe(premium_quartiles, hide_index=True, width="stretch")
    st.subheader("Respons per atribut nasabah dan kendaraan")

    for start in range(0, len(attribute_tables), 2):
        pair = attribute_tables[start : start + 2]
        cols = st.columns(len(pair))
        for col, (column_name, label, table_df) in zip(cols, pair):
            with col:
                render_attribute_response_block(
                    table_df,
                    column_name,
                    label,
                    avg_response,
                )


def render_segment_tab(
    segments: pd.DataFrame,
    top_n: int,
    min_segment: int,
) -> None:
    """Render segmentation lift chart, cumulative curve, table, and CSV export."""
    st.markdown(
        '<p class="tab-intro">Tab ini menggabungkan usia, riwayat kerusakan '
        "kendaraan, dan status asuransi sebelumnya untuk menentukan urutan "
        "prioritas kontak. Gunakan grafik kumulatif untuk melihat berapa "
        "banyak responden yang terjangkau saat menghubungi sebagian nasabah.</p>",
        unsafe_allow_html=True,
    )
    with st.expander("Apa arti istilah ini?"):
        st.write(
            "**Lift** menunjukkan seberapa sering suatu segmen tertarik "
            "dibanding rata-rata semua nasabah. Nilai 1,0 berarti sama dengan "
            "rata-rata; nilai 2,5 berarti sekitar 2,5 kali lebih sering."
        )
        st.write(
            "**Persentase kumulatif** menunjukkan total gabungan saat kita "
            "menghubungi segmen dari yang paling responsif ke bawah. Misalnya, "
            "jika menghubungi 30% nasabah teratas menghasilkan 70% responden "
            "tertarik, artinya tim dapat fokus pada sebagian kecil daftar "
            "nasabah namun tetap menjangkau mayoritas peminat."
        )

    if segments.empty:
        st.info(
            f"Tidak ada segmen dengan minimal {format_int(min_segment)} "
            "nasabah. Turunkan batas minimal segmen di sidebar."
        )
        return

    top_segments = segments.head(top_n).copy()
    top_segments["label"] = (
        top_segments["kelompok_usia"]
        + " | rusak: "
        + top_segments["Vehicle_Damage"].astype(str)
        + " | asuransi lama: "
        + top_segments["Previously_Insured"].astype(str)
    )

    col_lift, col_cum = st.columns(2)
    with col_lift:
        fig_lift = px.bar(
            top_segments.iloc[::-1],
            x="lift",
            y="label",
            orientation="h",
            color_discrete_sequence=[COLOR_ACCENT],
            labels={"lift": "Lift", "label": "Segmen"},
        )
        fig_lift.add_vline(
            x=1.0,
            line_dash="dash",
            line_color=COLOR_REFERENCE,
            line_width=1.5,
            annotation_text="Rata-rata (1,0)",
            annotation_position="top",
            annotation_font={"color": COLOR_TEXT_MUTED, "size": 11},
        )
        style_plotly_figure(
            fig_lift,
            f"Lift {len(top_segments)} segmen teratas",
            x_title="Lift dibanding rata-rata",
            y_title="",
            height=max(320, len(top_segments) * 38),
        )
        st.plotly_chart(fig_lift, width="stretch")

    with col_cum:
        curve = segments.sort_values("cum_nasabah_pct")
        fig_cum = go.Figure()
        fig_cum.add_trace(
            go.Scatter(
                x=curve["cum_nasabah_pct"],
                y=curve["cum_responden_pct"],
                mode="lines+markers",
                name="Urutan berdasarkan lift",
                line={"color": COLOR_ACCENT, "width": 2.5},
                marker={"size": 7, "color": COLOR_ACCENT},
            )
        )
        max_axis = max(
            float(curve["cum_nasabah_pct"].max()),
            float(curve["cum_responden_pct"].max()),
            100.0,
        )
        fig_cum.add_trace(
            go.Scatter(
                x=[0, max_axis],
                y=[0, max_axis],
                mode="lines",
                name="Acak",
                line={"color": COLOR_REFERENCE, "width": 1.5, "dash": "dash"},
            )
        )
        style_plotly_figure(
            fig_cum,
            "Kumulatif responden vs nasabah",
            x_title="Nasabah dihubungi (%)",
            y_title="Responden terjangkau (%)",
            height=max(320, len(top_segments) * 38),
        )
        fig_cum.update_xaxes(range=[0, 102])
        fig_cum.update_yaxes(range=[0, 102])
        st.plotly_chart(fig_cum, width="stretch")

    st.subheader("Tabel segmen dan lift")
    csv_bytes = segments.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Unduh CSV segmen",
        data=csv_bytes,
        file_name="segmen_lift.csv",
        mime="text/csv",
        icon=":material/download:",
    )
    st.dataframe(segments, hide_index=True, width="stretch")


def render_channel_tab(
    channels: pd.DataFrame,
    avg_response: float,
    min_segment: int,
) -> None:
    """Render sales channel rankings filtered by minimum customer count."""
    st.markdown(
        '<p class="tab-intro">Tab ini menampilkan peringkat saluran penjualan '
        "dari persentase ketertarikan tertinggi hingga terendah. Hanya saluran "
        "dengan jumlah nasabah minimal sesuai pengaturan di sidebar yang "
        "dihitung agar persentase tidak bias.</p>",
        unsafe_allow_html=True,
    )
    if channels.empty:
        st.info(
            f"Tidak ada saluran penjualan dengan minimal "
            f"{format_int(min_segment)} nasabah."
        )
        return

    chart_df = channels.head(MAX_CHANNELS_CHART).copy()
    chart_df["saluran"] = chart_df["saluran"].astype(str)
    fig = px.bar(
        chart_df,
        x="saluran",
        y="persen_tertarik",
        color_discrete_sequence=[COLOR_ACCENT],
        labels={
            "saluran": "Kode saluran penjualan",
            "persen_tertarik": "Tertarik (%)",
        },
    )
    fig.add_hline(
        y=avg_response,
        line_dash="dash",
        line_color=COLOR_REFERENCE,
        line_width=1.5,
        annotation_text=f"Rata-rata {format_decimal(avg_response, 2)}%",
        annotation_position="top right",
        annotation_font={"color": COLOR_TEXT_MUTED, "size": 11},
    )
    style_plotly_figure(
        fig,
        f"{len(chart_df)} saluran penjualan dengan respons tertinggi",
        x_title="Kode saluran penjualan",
        y_title="Tertarik (%)",
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(channels, hide_index=True, width="stretch")


def render_quality_tab(
    quality_summary: pd.DataFrame,
    duplicates: pd.DataFrame,
    null_summary: pd.DataFrame,
    category_values: dict[str, list[Any]],
) -> None:
    """Render data completeness, uniqueness, range, and duplicate checks."""
    st.markdown(
        '<p class="tab-intro">Tab ini memeriksa kesehatan data sebelum '
        "digunakan untuk pengambilan keputusan. Pastikan id nasabah bersifat "
        "unik, tidak ada nilai kosong yang mengganggu, dan rentang angka usia "
        "maupun premi masuk akal.</p>",
        unsafe_allow_html=True,
    )

    row = quality_summary.iloc[0]
    dup = duplicates.iloc[0]
    duplicate_ids = int(row["total_baris"]) - int(row["id_unik"])

    metrics_df = pd.DataFrame(
        [
            ("Total baris", format_int(row["total_baris"])),
            ("ID unik", format_int(row["id_unik"])),
            ("ID ganda", format_int(duplicate_ids)),
            (
                "Usia minimum - maksimum",
                f"{int(row['usia_min'])} - {int(row['usia_maks'])}",
            ),
            (
                "Premi minimum - maksimum",
                f"{format_int(row['premi_min'])} - {format_int(row['premi_maks'])}",
            ),
            ("Kelompok baris ganda (tanpa id)", format_int(dup["kelompok_ganda"])),
            ("Baris kelebihan (tanpa id)", format_int(dup["baris_kelebihan"])),
        ],
        columns=["pemeriksaan", "hasil"],
    )

    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader("Ringkasan pemeriksaan")
        st.dataframe(metrics_df, hide_index=True, width="stretch")
    with col_right:
        st.subheader("Nilai kosong per kolom")
        st.dataframe(null_summary, hide_index=True, width="stretch")

    st.subheader("Nilai unik pada kolom kategori")
    cat_rows = [
        {"kolom": col, "nilai_unik": ", ".join(str(v) for v in values)}
        for col, values in category_values.items()
    ]
    st.dataframe(
        pd.DataFrame(cat_rows),
        hide_index=True,
        width="stretch",
    )


def main() -> None:
    """Entry point for the Streamlit dashboard application."""
    st.set_page_config(
        page_title="Analisis Cross-Sell Asuransi",
        layout="wide",
    )
    apply_styles()

    st.markdown(
        (
            '<div class="page-header">'
            '<h1 class="page-title">Analisis Cross-Sell Asuransi</h1>'
            '<p class="page-subtitle">Jika tim pemasaran hanya bisa '
            "menghubungi sebagian nasabah, segmen mana yang sebaiknya "
            "didahulukan?</p>"
            "</div>"
        ),
        unsafe_allow_html=True,
    )

    dataset = load_dataset_source()
    if dataset is None:
        return

    cache_key, df = dataset
    min_segment, top_n = render_sidebar()
    conn = get_database_connection(cache_key, df)

    overview = cached_sql_query(cache_key, conn, "02_overview_age.sql", "overview")
    age_band = cached_sql_query(cache_key, conn, "02_overview_age.sql", "age_band")
    premium_quartiles = cached_sql_query(
        cache_key, conn, "03_vehicle_premium.sql", "premium_quartile"
    )
    attribute_tables = [
        (
            col_name,
            label,
            cached_sql_query(cache_key, conn, "03_vehicle_premium.sql", query_name),
        )
        for query_name, col_name, label in ATTRIBUTE_SPECS
    ]
    channels = cached_sql_query(
        cache_key,
        conn,
        "04_channel_ranking.sql",
        "channel_ranking",
        min_segment=min_segment,
    )
    segments = cached_sql_query(
        cache_key,
        conn,
        "05_segmentation_lift.sql",
        "segmentation_lift",
        min_segment=min_segment,
    )
    quality_summary = cached_sql_query(
        cache_key, conn, "01_data_quality.sql", "quality_summary"
    )
    duplicates = cached_sql_query(
        cache_key, conn, "01_data_quality.sql", "duplicate_rows"
    )

    avg_response = float(overview["persen_tertarik"].iloc[0])
    null_summary = get_null_summary(df)
    category_values = get_category_values(df)

    render_kpi(overview, segments)
    render_findings_box(overview, segments)

    tab_summary, tab_segment, tab_channel, tab_quality = st.tabs(
        [
            ":material/analytics: Ringkasan",
            ":material/group_work: Segmen",
            ":material/hub: Saluran penjualan",
            ":material/fact_check: Kualitas data",
        ]
    )

    with tab_summary:
        render_summary_tab(
            avg_response,
            age_band,
            attribute_tables,
            premium_quartiles,
        )
    with tab_segment:
        render_segment_tab(segments, top_n, min_segment)
    with tab_channel:
        render_channel_tab(channels, avg_response, min_segment)
    with tab_quality:
        render_quality_tab(
            quality_summary,
            duplicates,
            null_summary,
            category_values,
        )


if __name__ == "__main__":
    main()
