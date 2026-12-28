# Medicare Part D Fraud Risk Scoring (V2)

**Which doctors should fraud investigators check first?** This project gives every doctor in US Medicare Part D (the government's drug plan) a fraud risk score. It uses public data, SQL Server, Python and XGBoost.

**Result:** the final model has a test ROC-AUC of **0.840**. Checking only the top 1% of doctors finds **16.7% of all fraud**, which is 16.7 times better than picking doctors at random.

**Try the live app:** [Medicare Fraud Risk Calculator](https://medicare-fraud-risk.streamlit.app/)

## Main finding

Many fraud doctors slow down before they are banned. **53% of fraud doctors lost more than half of their prescriptions in two years**, compared with 13% of normal doctors.

<img src="images/slow_down_before_ban.png" alt="Bar chart: 53% of fraud doctors and 13% of normal doctors lost more than half of their claims in two years" width="480">

*"Claims" in the chart means prescriptions.*

Comparing each doctor with the same doctor two years before is the new idea in V2. It improved the test ROC-AUC from 0.789 ([V1](https://github.com/VishalS255/Medicare-fraud-risk)) to **0.840**.

## Data

The data is public, but it is too big for GitHub (2.4 GB), so it is not in this repo.

| Source | Used for |
|---|---|
| [CMS Medicare Part D Prescribers, by Provider](https://www.datalumos.org/datalumos/project/227663/version/V1/view): 2019, 2021 and 2023 | One row for each doctor in each year: prescriptions, drug cost, patients |
| The same source: 2017 | Only to compare the 2019 doctors with two years before |
| [OIG LEIE ban list](https://oig.hhs.gov/exclusions/exclusions_list.asp) (October 2026) | Fraud labels |

- **Label:** 1 = banned for a fraud-related reason in the next 2 years, 0 = not banned
- **Training data:** 2019 and 2021 (2,527,968 rows, 453 fraud)
- **Test data:** 2023 (1,380,617 rows, 281 fraud), so the model is tested on a later year
- "Doctors" here means everyone who prescribes medicines, including dentists and nurse practitioners

## How it works

5 CSV files → SQL Server → Parquet file → Python notebook → ranked list of doctors

1. **SQL Server:** loads the raw files, creates the fraud labels and builds one clean table with 3.9 million rows and 34 columns.
2. **Cleaning and EDA:** missing values, skewed columns, correlation, fraud vs normal doctors.
3. **Features:** 26 features, such as cost per patient, comparison with the same doctor type, and change over two years.
4. **Imbalance:** only 1 in 5,300 doctors is fraud. I compared class weights, SMOTE and ADASYN. Class weights scored best with the final model.
5. **Models:** I trained 5 models, then tuned XGBoost with 5-fold cross-validation.

## Results on the 2023 test data

| Model | ROC-AUC | PR-AUC | Recall | Precision |
|---|---|---|---|---|
| **XGBoost (tuned)** | **0.8396** | **0.0020** | **0.5409** | **0.0011** |
| Logistic Regression | 0.7935 | 0.0012 | 0.6726 | 0.0006 |
| SVM (linear) | 0.7935 | 0.0011 | 0.6868 | 0.0006 |
| XGBoost | 0.7776 | 0.0013 | 0.1246 | 0.0027 |
| Random Forest | 0.7717 | 0.0015 | 0.0000 | 0.0000 |
| Decision Tree | 0.5154 | 0.0003 | 0.0356 | 0.0015 |

Accuracy is not in this table because it misleads: a model that calls every doctor normal is 99.98% accurate, but it catches nobody.

<img src="images/roc_curves.png" alt="ROC curves of all six models. Tuned XGBoost is the highest, with an AUC of 0.84" width="480">

**How much fraud is at the top of the ranked list?**

| Check only the | Doctors to check | Fraud doctors found | Share of all fraud | Better than random |
|---|---|---|---|---|
| Top 1% | 13,806 | 47 of 281 | 16.7% | 16.7x |
| Top 5% | 69,030 | 115 of 281 | 40.9% | 8.2x |
| Top 10% | 138,061 | 153 of 281 | 54.4% | 5.4x |

**V1 vs V2**

| | V1 | V2 |
|---|---|---|
| Test ROC-AUC | 0.789 | **0.840** |
| Fraud doctors found in the top 1% | 38 | **47** |
| False alarms at the default cut-off | 193,888 | **134,308** |

## How to run it

1. Download the files and save them in `data/raw` with these names: `leie.csv`, `partd_2017.csv`, `partd_2019.csv`, `partd_2021.csv`, `partd_2023.csv`.
2. In SQL Server, run the scripts in the `sql` folder in order, from 01 to 09. First change the file paths in scripts 01, 05 and 08 to your own folder.
3. Install the Python packages: `pip install -r requirements.txt`
4. Open `notebook/medicare_fraud_classification_V2.ipynb`. The first time, remove the `#` from the three SQL cells in section 1.1, so the notebook can read the SQL table and save the Parquet file. Then run all the cells.

I used Python 3.14, SQL Server 2025 and ODBC Driver 18. The ban list is updated every month, so a newer file can give slightly different results.

## Limits

- "Fraud" here means banned. Fraud that nobody caught counts as normal.
- A drop in prescriptions can come late, after an investigation has already started.
- The test data has only 281 fraud doctors, so the true ROC-AUC can be about 0.81 to 0.87.
- A high score is not proof of fraud. It only helps to decide who to check first. A person must make the final decision.

## Next steps

- Add Medicare Part B data (medical services)
- Add the years in between
- Explain each score with SHAP in the app.

## Author

**Vishal Surwase** | [LinkedIn](https://www.linkedin.com/in/vishal-surwase-435163170) | [GitHub](https://github.com/VishalS255)

License: Apache 2.0
