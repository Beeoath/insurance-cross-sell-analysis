-- Pertanyaan: Bagaimana respons berdasarkan profil kendaraan, gender, dan kuartil premi?

-- query: vehicle_damage
SELECT
  Vehicle_Damage,
  COUNT(*) AS nasabah,
  ROUND(100.0 * AVG(Response), 2) AS persen_tertarik
FROM customers
GROUP BY Vehicle_Damage
ORDER BY persen_tertarik DESC;

-- query: previously_insured
SELECT
  Previously_Insured,
  COUNT(*) AS nasabah,
  ROUND(100.0 * AVG(Response), 2) AS persen_tertarik
FROM customers
GROUP BY Previously_Insured
ORDER BY persen_tertarik DESC;

-- query: vehicle_age
SELECT
  Vehicle_Age,
  COUNT(*) AS nasabah,
  ROUND(100.0 * AVG(Response), 2) AS persen_tertarik
FROM customers
GROUP BY Vehicle_Age
ORDER BY persen_tertarik DESC;

-- query: gender
SELECT
  Gender,
  COUNT(*) AS nasabah,
  ROUND(100.0 * AVG(Response), 2) AS persen_tertarik
FROM customers
GROUP BY Gender
ORDER BY persen_tertarik DESC;

-- query: premium_quartile
WITH q AS (
  SELECT
    Annual_Premium,
    Response,
    NTILE(4) OVER (ORDER BY Annual_Premium) AS kuartil_premi
  FROM customers
)
SELECT
  kuartil_premi,
  MIN(Annual_Premium) AS premi_terendah,
  MAX(Annual_Premium) AS premi_tertinggi,
  ROUND(100.0 * AVG(Response), 2) AS persen_tertarik
FROM q
GROUP BY kuartil_premi
ORDER BY kuartil_premi;
