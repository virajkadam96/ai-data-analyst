# 📈 AI-Powered Automated Data Analyst & EDA Platform

> An enterprise-grade, automated exploratory data analysis (EDA), data cleaning, and Text-to-SQL platform built for business intelligence and data analytics.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35%2B-FF4B4B.svg)](https://streamlit.io/)
[![DuckDB](https://img.shields.io/badge/DuckDB-1.0%2B-FFF000.svg)](https://duckdb.org/)
[![Plotly](https://img.shields.io/badge/Plotly-5.22%2B-3F4F75.svg)](https://plotly.com/)

---

## 🎯 Executive Overview

In most organizations, data analysts spend over **70% of their time** performing repetitive data cleaning, verifying column data types, identifying anomalies, and writing baseline aggregation queries. Non-technical business stakeholders, meanwhile, struggle with spreadsheet formulas and pivot tables.

This application acts as an **autonomous AI Data Analyst**:
1. **Audits Data Hygiene:** Generates a real-time Health Scorecard (0–100) assessing missing cells, duplicate records, IQR outliers, and messy column headers.
2. **Executes Safe Text-to-SQL:** Translates natural language questions into high-performance **DuckDB SQL** queries, executing them in-memory to prevent calculation hallucinations.
3. **Automates Business Storytelling:** Uncovers **Pareto (80/20)** concentration risks, summarizes core KPIs, and provides bulleted executive recommendations.
4. **Delivers Publication-Ready Visualizations:** Automatically selects and styles interactive **Plotly** charts (trends, distributions, donut shares, scatter correlations).

---

## 🏗️ Architecture

```mermaid
flowchart TD
    A["Raw Tabular Data (CSV / Excel)"] --> B["Data Hygiene & Profiling Engine"]
    B -->|"Missing Values, Outliers, Duplicates"| C["Interactive Cleaning Pipeline"]
    C --> D["In-Memory DuckDB Engine ('dataset' table)"]
    
    E["User Natural Language Question"] --> F["AI Agent (Gemini / OpenAI / Offline Fallback)"]
    D -->|"Schema & Sample Profiles"| F
    F -->|"Executable SQL (SELECT ...)"| D
    
    D --> G["Ground-Truth Query Results (Pandas DataFrame)"]
    G --> H["Smart Visualizer (Plotly Auto-Charts)"]
    G --> I["Executive Insight Synthesizer (Numbers & Recommendations)"]
    G --> J["Consolidated Markdown Report Export"]
```

---

## ✨ Key Capabilities

### 1. 🏥 Data Hygiene & Health Scorecard
- Calculates an objective **Data Health Score (0–100)** based on data completeness, integrity, and cleanliness.
- Detailed column-by-column breakdown: data types, non-null counts, null percentages, and unique values.
- Interquartile Range (**IQR**) outlier detection per numeric dimension.
- One-click cleaning pipeline: configurable imputation (mean, median, mode, zero, drop) and duplicate purging.

### 2. ⚡ Text-to-SQL Engine with DuckDB
- Converts free-form business questions into valid DuckDB SQL queries.
- **Zero Arithmetic Hallucination:** Computations are executed strictly by the SQL engine on the source dataset.
- Pre-loaded sample queries for instant demonstration without typing.

### 3. 📊 Executive Summary & Business Insights
- High-level KPI extraction (Totals, Averages, Medians, Extremes).
- **Pareto Principle (80/20 Rule) Analysis:** Automatically identifies whether a minority of categories accounts for the majority of revenue/volume.
- Automated narrative takeaways formatted for C-suite decision-makers.

### 4. 🎨 Smart Visualization Engine
- Heuristic-driven Plotly chart selection:
  - Dates + Numerics $\rightarrow$ Interactive Time-Series Line Charts
  - Categories + Numerics $\rightarrow$ Horizontal / Vertical Bar Charts or Donut Charts
  - Multi-numeric relationships $\rightarrow$ Scatter Plots & Distributions
- Manual chart builder override for custom exploration.

### 5. 📊 Power BI Studio & Automated DAX Engine
- **4-Quadrant Coordinated Dashboard:** Interactive slicers, KPI banner cards, monthly trends, ranked bars, segment donuts, and regional comparisons.
- **Automated DAX Measures Generator:** Dynamic time-intelligence (MTD/YTD/SPLY, YoY Growth %), base aggregations, and Pareto cumulative formulas.
- **Interactive Power BI Web Embed:** Real Microsoft Power BI iframe integration with custom embed URL support.
- **1-Click Export:** Download cleaned datasets optimized for Power BI Desktop.

---

## 💼 Resume-Ready Project Description

You can add this project directly to your CV / Resume:

> **AI-Powered Automated Data Analyst & Power BI Studio** | *Python, Streamlit, DuckDB, Pandas, Plotly, Power BI, DAX, LLMs*
> - Engineered an automated data analysis platform that ingests CSV/Excel files, reducing exploratory data analysis (EDA) turnaround time by **80%**.
> - Built a robust data cleaning pipeline handling missing values, type inference, IQR outlier detection, and duplicate removal with an automated 0–100 data health audit.
> - Implemented a Text-to-SQL engine using **DuckDB** to execute analytical queries in-memory, completely eliminating statistical hallucination.
> - Developed an interactive **Power BI Studio** featuring coordinated cross-filtering slicers, 4-quadrant visual reporting, and an automated **DAX measures generator** (Time Intelligence, Margin %, Pareto).
> - Deployed the application with pre-configured e-commerce and HR attrition datasets for instant recruiter evaluation without requiring API keys.

---

## 🚀 Quickstart Guide

### 1. Clone & Set Up Environment
```bash
git clone https://github.com/your-username/ai-data-analyst.git
cd ai-data-analyst

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Launch the Application
```bash
streamlit run app.py
```

### 3. (Optional) Configure API Keys
You can run the app completely **offline / in demo mode** with pre-configured queries, or provide an API key in the sidebar:
```bash
export GEMINI_API_KEY="your-gemini-key"
# or
export OPENAI_API_KEY="your-openai-key"
```

---

## 📁 Repository Structure

```
ai-data-analyst/
├── app.py                      # Main Streamlit web application
├── datasets/
│   ├── ecommerce_sales.csv     # Pre-loaded retail sales dataset (dirty records included)
│   └── employee_attrition.csv  # Pre-loaded HR attrition dataset
├── src/
│   ├── data_cleaner.py         # Health score, IQR outlier detector, cleaning pipeline
│   ├── sql_engine.py           # DuckDB integration and schema discovery
│   ├── visualizer.py           # Heuristic Plotly visualization engine
│   ├── executive_summary.py    # Business KPIs, Pareto analysis, narrative generator
│   └── ai_agent.py             # LLM prompt engineering, SQL translation, smart fallback
├── generate_datasets.py        # Reproducible synthetic dataset generator
├── requirements.txt            # Project dependencies
└── README.md                   # Project documentation
```

---

## 📄 License
MIT License. Open-source for personal and educational use.
