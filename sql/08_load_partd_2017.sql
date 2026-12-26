USE MedicareFraud;
GO

-- Same empty structure as the 2019 table
DROP TABLE IF EXISTS dbo.stg_partd_2017;
SELECT TOP 0 * INTO dbo.stg_partd_2017 FROM dbo.stg_partd_2019;
GO

-- Load the 2017 file
BULK INSERT dbo.stg_partd_2017
FROM 'C:\Projects\MedicareV2\data\raw\partd_2017.csv'
WITH (FORMAT = 'CSV', FIRSTROW = 2, FIELDQUOTE = '"',
      ROWTERMINATOR = '0x0a', CODEPAGE = '65001', TABLOCK);
GO

-- Check the result
SELECT COUNT(*) AS total_rows,
       SUM(CASE WHEN Bene_Avg_Risk_Scre LIKE '%' + CHAR(13) THEN 1 ELSE 0 END) AS hidden_chars
FROM dbo.stg_partd_2017;