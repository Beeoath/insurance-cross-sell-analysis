-- Pertanyaan: Saluran penjualan mana yang paling efektif untuk menawarkan asuransi?

-- query: channel_ranking
SELECT
  Policy_Sales_Channel AS saluran,
  COUNT(*) AS nasabah,
  ROUND(100.0 * AVG(Response), 2) AS persen_tertarik,
  RANK() OVER (ORDER BY AVG(Response) DESC) AS peringkat
FROM customers
GROUP BY Policy_Sales_Channel
HAVING COUNT(*) >= :min_segment
ORDER BY peringkat;
