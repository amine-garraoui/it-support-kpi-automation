# IT Support KPI Automation

A Python tool that turns raw helpdesk exports into monthly IT support KPIs: an interactive dashboard, a REST API, and ready-to-send PDF and Excel reports.

It replaces a manual Excel process: instead of copying tickets into spreadsheets every month, you drop the exports into a folder and get the full report in seconds.

> Built during an internship. This public version runs on **synthetic data only**: every name, ticket, site, and business unit in this repository is fake.

## Features

- **Data ingestion**: CSV, CSV.GZ, XLSX, and XLS, with automatic encoding and separator detection
- **Data cleaning**: column name normalization, date parsing, status mapping, and joins between tickets, satisfaction surveys, and the employee directory
- **Monthly KPIs**: opened and closed tickets, tickets opened and closed in the same month, average resolution time, satisfaction rates, survey participation rate
- **Breakdowns** by site, business unit, and ticket topic
- **Anomaly detection** on resolution time and satisfaction (rolling mean and standard deviation)
- **Month-over-month comparison**
- **Privacy by design**: sensitive columns (emails, phone numbers, free-text comments) are dropped before processing
- **Streamlit dashboard** with file upload
- **FastAPI REST API** with Swagger documentation
- **PDF and Excel exports**
- **Unit tests** with pytest, plus a **Dockerfile** that runs as a non-root user

## Tech stack

Python 3.12 · pandas · Streamlit · Plotly · FastAPI · ReportLab · openpyxl · pytest · Docker

## Quick start

```bash
pip install -r requirements.txt

# 1. Generate synthetic data in data/sample/
python scripts/generate_sample_data.py

# 2. Launch the dashboard at http://localhost:8501
python -m streamlit run app.py

# 3. Or launch the API with Swagger at http://localhost:8000/docs
python -m uvicorn api.main:app --reload

# 4. Or generate the PDF and Excel reports for one month
python scripts/generate_monthly_report.py --month 2026-05

# Run the tests
python -m pytest
```

With Docker:

```bash
docker build -t it-support-kpi .
docker run -p 8501:8501 it-support-kpi
```

## API endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/months` | Months available in the data |
| GET | `/kpi/{month}` | Main KPIs for a month (`YYYY-MM`) |
| GET | `/kpi/{month}/par-site` | Tickets per site |
| GET | `/kpi/{month}/sujets` | Most frequent ticket topics |
| GET | `/satisfaction/{month}` | Satisfaction details |
| GET | `/export/{month}` | Generate the PDF and Excel reports |

## KPI definitions

| KPI | Definition |
| --- | --- |
| Opened tickets | Tickets whose opening date falls in the selected month |
| Closed tickets | Tickets whose resolution date falls in the selected month |
| Opened and closed same month | Tickets opened and resolved in the selected month |
| Average resolution time | Mean resolution delay of the tickets closed in the month |
| Satisfaction rate | Share of "satisfied" or "very satisfied" answers (4 or 5 out of 5) |
| Participation rate | Survey answers in the month divided by opened tickets |

If an expected column is missing, the dashboard shows "Donnee indisponible" instead of a wrong value.

## Project structure

```text
api/          FastAPI application
core/         ingestion, cleaning, KPIs, anomalies, anonymization
dashboard/    Streamlit interface
reports/      PDF and Excel exports
scripts/      sample data generator and monthly report script
tests/        pytest unit tests
data/sample/  synthetic input data (generated)
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the data flow.

## Using your own data

Put your exports in `data/input/` (git-ignored) and update the paths in `config.yaml`. The column names are matched with aliases, so French or English helpdesk exports work as long as they contain a ticket ID and an opening date.
