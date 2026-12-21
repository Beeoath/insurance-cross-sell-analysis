# Analisis Cross-Sell Asuransi

Proyek portofolio data analyst yang memakai SQL (SQLite), Python, dan Streamlit untuk menjawab satu pertanyaan: pada kampanye cross-sell asuransi kendaraan, nasabah mana yang sebaiknya dihubungi lebih dulu?

## Pertanyaan bisnis

Jika tim pemasaran hanya dapat menghubungi sebagian nasabah asuransi kesehatan, segmen mana yang sebaiknya didahulukan agar peluang respons tetap tinggi?

## Data

Dataset: Health Insurance Cross Sell Prediction dari Kaggle (`data/train.csv`).

Kolom yang dipakai: `id`, `Gender`, `Age`, `Driving_License`, `Region_Code`, `Previously_Insured`, `Vehicle_Age`, `Vehicle_Damage`, `Annual_Premium`, `Policy_Sales_Channel`, `Vintage`, `Response`.

File `train.csv` perlu ada di folder `data/`. Kalau belum ada, dashboard Streamlit menyediakan tombol unggah.

## Metode

Semua perhitungan dijalankan dengan SQL di SQLite lewat folder `sql/`. Skrip analisis dan dashboard memakai query yang sama, jadi tidak ada logika yang ditulis dua kali.

- CTE (`WITH`) untuk menyusun tahap agregasi dan membandingkan segmen dengan total populasi.
- `CASE` untuk mengelompokkan usia.
- `NTILE(4)` untuk membagi premi tahunan menjadi empat kuartil.
- `RANK()` untuk meranking saluran penjualan.
- Window function (`SUM() OVER`) untuk persentase kumulatif responden terhadap nasabah yang dihubungi.
- Parameter bernama (`:min_segment`) untuk menyaring segmen kecil tanpa menyisipkan string ke dalam query.

## Temuan utama

[isi setelah dijalankan]

## Cara menjalankan

Pasang dependensi:

```bash
pip install -r requirements.txt
```

Jalankan analisis dan ekspor tabel CSV ke folder `hasil/`:

```bash
python analysis.py
```

Jalankan dashboard:

```bash
streamlit run app.py
```

Jalankan pengujian query (butuh `pip install -r requirements-dev.txt`):

```bash
pytest
```

## Struktur proyek

```text
.
├── .streamlit/config.toml
├── data/train.csv
├── sql/
│   ├── 01_data_quality.sql
│   ├── 02_overview_age.sql
│   ├── 03_vehicle_premium.sql
│   ├── 04_channel_ranking.sql
│   └── 05_segmentation_lift.sql
├── tests/test_queries.py
├── analysis.py
├── app.py
├── db.py
├── requirements.txt
└── requirements-dev.txt
```

## Keterbatasan

- Dataset ini publik dari Kaggle, bukan data internal perusahaan asuransi mana pun.
- Analisisnya deskriptif: menunjukkan pola historis, bukan hubungan sebab-akibat.
- Segmen dengan jumlah nasabah di bawah ambang minimal dibuang, jadi persentase kumulatif di tabel segmentasi bisa berhenti di bawah 100%.
