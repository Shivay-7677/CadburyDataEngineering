# Cadbury – Intelligent Sales, Inventory and Distribution Data Engineering System

An end-to-end ETL pipeline built with **Python, Pandas, NumPy, MySQL, SQLAlchemy and Matplotlib**.
It reads four raw CSV files, explores, cleans and validates them, keeps the valid records,
saves the rejected records together with their reasons, loads everything into MySQL, and
produces business reports and charts.

## Pipeline flow

```
products.csv  retailers.csv  sales.csv  inventory.csv
        \           |            |           /
         1. Extract  ->  2. Explore  ->  3. Clean  ->  4. Validate
                                                     /            \
                                             Valid records    Rejected records (+ reasons)
                                                   |                 |
                                    5. Transform & Consolidate       |
                                                   \                 /
                                                6. Load into MySQL (12 tables)
                                                            |
                                     Pandas analytics, reports and charts
```

## Folder structure

```
cadbury_data_engineering/
├── config/
│   ├── database.py              MySQL connection settings (SQLAlchemy engine)
│   └── logging_config.py        logging to the console and logs/etl_pipeline.log
├── data/
│   ├── raw/                     the 4 input CSV files go here
│   ├── cleaned/                 cleaned_*.csv       (valid records after cleaning)
│   ├── rejected/                rejected_*.csv + consolidated_rejected.csv
│   └── consolidated/            consolidated_sales.csv, consolidated_inventory.csv
├── services/
│   ├── extract_service.py         Phase 1: read the CSVs
│   ├── exploration_service.py     Phase 2: head, info, describe, missing values, duplicates
│   ├── cleaning_service.py        Phase 3: trim, change case, convert types, standardize values
│   ├── validation_service.py      Phase 4: rules P01–P07, R01–R07, S01–S10, I01–I07
│   ├── transformation_service.py  Phase 5: derived columns, joins, consolidation
│   ├── load_service.py            Phase 6: create the database and tables, load the data
│   ├── analytics_service.py       25 Pandas analytics + 12 business reports
│   ├── visualization_service.py   10 Matplotlib charts
│   └── etl_service.py             runs all the phases in order
├── reports/
│   ├── csv/                     12 business reports + data_exploration_report.csv
│   └── charts/                  10 PNG charts
├── sql/
│   ├── create_tables.sql        12 tables with primary keys and foreign keys
│   └── analytics_queries.sql    25 MySQL analytics queries + a VIEW
├── logs/etl_pipeline.log
├── main.py
├── requirements.txt
└── README.md
```

## How to run

1. Install the libraries:
   ```
   pip install -r requirements.txt
   ```
2. Copy `products.csv`, `retailers.csv`, `sales.csv` and `inventory.csv` into `data/raw/`.
3. Set your MySQL password in the same terminal (it is never stored in the code):
   ```
   PowerShell:  $env:DB_PASSWORD = "your_password"
   ```
   Optional settings: `DB_USER` (default `root`), `DB_HOST` (`localhost`), `DB_PORT` (`3306`).
4. Run the pipeline from the project folder:
   ```
   python main.py
   ```
5. Open `sql/analytics_queries.sql` in MySQL Workbench and run the 25 queries.

The database `cadbury_data_engineering_db` and all 12 tables are created automatically.
If MySQL cannot be reached, the error is logged and the CSV reports and charts are still generated.

## Key design decisions

| Topic | How it is handled |
|---|---|
| Reading the raw data | Every column is read as text (`dtype=str`), so the original values are never changed and can be shown exactly as they were in the rejected files. |
| Duplicates | The first record with an ID is kept. Later records with the same ID are marked `is_duplicate` and rejected with rule P02, R02, S01 or I01. Nothing is silently deleted. |
| Missing values | Mandatory fields are never filled with made-up values; those records are rejected. Only optional descriptive fields (manufacturing location, warehouse city, retailer type and retailer status) get the default `Unknown`. |
| Several errors in one record | Every failed rule is recorded, for example `S04: Quantity must be greater than zero; S06: Discount must be between 0 and 100`. |
| Order of validation | Products and retailers are validated first. Sales and inventory can only refer to valid product and retailer IDs (rules S02, S03 and I02). |
| Count check | `extracted = valid + rejected` is checked on every run. The pipeline stops if the numbers do not match. |
| Profit margin when net revenue is 0 | `np.where(net_amount != 0, profit / net_amount * 100, 0)` |
| Stock status | `np.select`: closing stock 0 → Out of Stock, closing stock at or below the reorder level → Low Stock, above the reorder level → Available. |
| Sales vs inventory | Kept as two separate consolidated datasets, so sales revenue is not counted again for every warehouse. |
| Running the pipeline again | Valid tables are emptied and reloaded inside one transaction, so they never hold duplicates. Rejected tables and `etl_execution_summary` add new rows with a new `batch_id`, so the history of every run is kept. |

## ETL execution results

| Dataset | Extracted | Valid | Rejected | Rejection % |
|---|---|---|---|---|
| Products | 50 | 45 | 5 | 10.00 |
| Retailers | 100 | 90 | 10 | 10.00 |
| Sales | 1000 | 920 | 80 | 8.00 |
| Inventory | 150 | 132 | 18 | 12.00 |
| **Total** | **1300** | **1187** | **113** | **8.69** |

Data acceptance rate: **91.31%**. Extracted = valid + rejected holds (1300 = 1187 + 113).

`inventory.csv` was created for this project. Its product IDs are P001–P045, the products that pass
validation, and it deliberately contains every inventory data quality issue listed in the case study.

## Key business findings

| Metric | Value |
|---|---|
| Sales transactions | 920 |
| Quantity sold | 1,88,300 units |
| Gross revenue | ₹1,89,00,350 |
| Discount given | ₹16,65,533 |
| Net revenue | ₹1,72,34,817 |
| Profit | ₹57,18,277 |
| Average transaction value | ₹18,733.50 |
| Best-selling product (revenue) | Celebrations 450g |
| Top retailer | Metro Mart Mysuru 2 |
| Products with zero sales | Gems 16g, Gems 35g, Gems 80g |
| Retailers without transactions | R086 – R090 |
| Stock status (132 records) | 112 Available, 15 Low Stock, 5 Out of Stock |

## How each phase works (for the demonstration)

1. **Extract** – `pd.read_csv(dtype=str, keep_default_na=False)` reads each file as text, after
   `os.path.exists()` checks that the file is there. A missing file raises `FileNotFoundError`, which is
   logged before the pipeline stops.
2. **Explore** – `head`, `tail`, `shape`, `columns`, `dtypes`, `info`, `describe`, `isnull().sum()`,
   `duplicated()`, `unique()`, `value_counts()`, `min/max/mean`. The result is saved as
   `data_exploration_report.csv`.
3. **Clean** – column names are standardized and spaces are stripped. `""` becomes `NaN`. IDs are
   upper-cased, names capitalized, and cities, states, regions, categories and payment modes mapped to one
   spelling each. Columns are converted with `pd.to_numeric` / `pd.to_datetime` (`errors="coerce"`, so bad
   values become NaN). Duplicate IDs are marked, not removed.
4. **Validate** – each rule is one line: `(rule_id, message, mask_of_rows_that_pass)`.
   `collect_reasons()` joins the messages of every rule a row fails. Valid rows keep their cleaned
   values. Rejected rows keep their original values plus `source_file`, `source_row_number`,
   `record_id`, `rejection_reason`, `rejected_at` and `batch_id`.
5. **Transform** – revenue, discount, cost, profit and margin columns are added (`np.where` avoids
   dividing by zero). Month, year and quarter come from `.dt`. Stock status comes from `np.select`. Two
   inner joins build `consolidated_sales`, a left join finds products and retailers without sales, and an
   outer join finds product and inventory mismatches.
6. **Load** – SQLAlchemy creates the database, runs `create_tables.sql`, and loads every DataFrame with
   `to_sql`, all in one transaction.
7. **Analyse** – 25 Pandas results are printed. 12 CSV reports and 10 PNG charts are saved.

## Database tables (12)

`products`, `retailers`, `sales`, `inventory`, `consolidated_sales`, `consolidated_inventory`,
`rejected_products`, `rejected_retailers`, `rejected_sales`, `rejected_inventory`,
`consolidated_rejected_records`, `etl_execution_summary`

The rejected tables store every source column as `VARCHAR`, so invalid values such as `-50` or `abc`
can be stored exactly as they arrived.
