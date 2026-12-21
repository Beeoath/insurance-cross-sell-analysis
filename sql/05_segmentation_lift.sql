-- Pertanyaan: Segmen nasabah mana yang memiliki lift dan cakupan responden tertinggi?

-- query: segmentation_lift
WITH seg AS (
  SELECT
    CASE
      WHEN Age < 30 THEN 'Di bawah 30'
      WHEN Age < 50 THEN '30-49'
      ELSE '50+'
    END AS kelompok_usia,
    Vehicle_Damage,
    Previously_Insured,
    Response
  FROM customers
),
agg AS (
  SELECT
    kelompok_usia,
    Vehicle_Damage,
    Previously_Insured,
    COUNT(*) AS nasabah,
    SUM(Response) AS tertarik
  FROM seg
  GROUP BY
    kelompok_usia,
    Vehicle_Damage,
    Previously_Insured
  HAVING COUNT(*) >= :min_segment
),
tot AS (
  SELECT
    COUNT(*) AS n,
    SUM(Response) AS r
  FROM customers
)
SELECT
  kelompok_usia,
  Vehicle_Damage,
  Previously_Insured,
  nasabah,
  tertarik,
  ROUND(100.0 * tertarik / nasabah, 2) AS persen_tertarik,
  ROUND(
    (1.0 * tertarik / nasabah) / (1.0 * tot.r / tot.n),
    2
  ) AS lift,
  ROUND(
    100.0 * SUM(tertarik) OVER (
      ORDER BY 1.0 * tertarik / nasabah DESC
    ) / tot.r,
    1
  ) AS cum_responden_pct,
  ROUND(
    100.0 * SUM(nasabah) OVER (
      ORDER BY 1.0 * tertarik / nasabah DESC
    ) / tot.n,
    1
  ) AS cum_nasabah_pct
FROM agg, tot
ORDER BY lift DESC;
