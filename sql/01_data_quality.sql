-- Pertanyaan: Apakah data memiliki id ganda, rentang nilai janggal, atau baris duplikat?

-- query: quality_summary
SELECT
  COUNT(*) AS total_baris,
  COUNT(DISTINCT id) AS id_unik,
  MIN(Age) AS usia_min,
  MAX(Age) AS usia_maks,
  MIN(Annual_Premium) AS premi_min,
  MAX(Annual_Premium) AS premi_maks
FROM customers;

-- query: duplicate_rows
SELECT
  COUNT(*) AS kelompok_ganda,
  COALESCE(SUM(n - 1), 0) AS baris_kelebihan
FROM (
  SELECT
    COUNT(*) AS n
  FROM customers
  GROUP BY
    Gender,
    Age,
    Driving_License,
    Region_Code,
    Previously_Insured,
    Vehicle_Age,
    Vehicle_Damage,
    Annual_Premium,
    Policy_Sales_Channel,
    Vintage,
    Response
  HAVING COUNT(*) > 1
);
