USE MedicareFraud;
GO

DROP TABLE IF EXISTS dbo.partd_clean_v2;
GO

-- Old numbers: each file is matched with the data year two years later
WITH old_data AS (
    SELECT 2019 AS data_year, Prscrbr_NPI, Tot_Clms, Tot_Drug_Cst, Tot_Benes FROM dbo.stg_partd_2017
    UNION ALL
    SELECT 2021, Prscrbr_NPI, Tot_Clms, Tot_Drug_Cst, Tot_Benes FROM dbo.stg_partd_2019
    UNION ALL
    SELECT 2023, Prscrbr_NPI, Tot_Clms, Tot_Drug_Cst, Tot_Benes FROM dbo.stg_partd_2021
)
SELECT c.*,
       TRY_CAST(o.Tot_Clms AS INT)               AS prev_tot_clms,
       TRY_CAST(o.Tot_Drug_Cst AS DECIMAL(18,2)) AS prev_tot_drug_cst,
       TRY_CAST(o.Tot_Benes AS INT)              AS prev_tot_benes
INTO dbo.partd_clean_v2
FROM dbo.partd_clean c
LEFT JOIN old_data o
  ON o.data_year = c.data_year
 AND o.Prscrbr_NPI = c.npi;
GO

-- Check the result
SELECT data_year,
       COUNT(*)             AS doctors,
       SUM(fraud_label)     AS fraud,
       COUNT(prev_tot_clms) AS with_old_data
FROM dbo.partd_clean_v2
GROUP BY data_year
ORDER BY data_year;