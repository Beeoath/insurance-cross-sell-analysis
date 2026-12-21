-- Pertanyaan: Berapa tingkat ketertarikan keseluruhan dan bagaimana bedanya per usia?

-- query: overview
SELECT
  COUNT(*) AS nasabah,
  SUM(Response) AS tertarik,
  ROUND(100.0 * AVG(Response), 2) AS persen_tertarik,
  ROUND(AVG(Annual_Premium), 0) AS rata_rata_premi
FROM customers;

-- query: age_band
WITH banded AS (
  SELECT
    *,
    CASE
      WHEN Age < 25 THEN '1. <25'
      WHEN Age < 35 THEN '2. 25-34'
      WHEN Age < 45 THEN '3. 35-44'
      WHEN Age < 55 THEN '4. 45-54'
      ELSE '5. 55+'
    END AS kelompok_usia
  FROM customers
)
SELECT
  kelompok_usia,
  COUNT(*) AS nasabah,
  ROUND(100.0 * AVG(Response), 2) AS persen_tertarik
FROM banded
GROUP BY kelompok_usia
ORDER BY kelompok_usia;

-- query: customers_powerbi
SELECT
  *,
  CASE
    WHEN Age < 25 THEN '<25'
    WHEN Age < 35 THEN '25-34'
    WHEN Age < 45 THEN '35-44'
    WHEN Age < 55 THEN '45-54'
    ELSE '55+'
  END AS Kelompok_Usia
FROM customers;
