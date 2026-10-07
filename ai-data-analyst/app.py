"""
AI Data Analyst - Automated EDA, Data Hygiene, Text-to-SQL, and Insights
A portfolio-grade web application built with Streamlit, DuckDB, Pandas, and Plotly.
"""

import os
import streamlit as st
import pandas as pd
import numpy as np

from src.data_cleaner import DataCleaner
from src.sql_engine import SQLEngine
from src.visualizer import Visualizer
from src.executive_summary import ExecutiveSummaryEngine
from src.ai_agent import AIAgent
from src.powerbi_studio import PowerBIStudio
from src.excel_exporter import ExcelExporter
from src.excel_customizer import ExcelCustomizer

# Page Configuration
st.set_page_config(
    page_title="AI Data Analyst | Automated EDA & SQL",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .metric-card {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 12px;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        font-weight: 600;
        font-size: 1rem;
    }
    .badge-clean {
        background-color: #dcfce7;
        color: #166534;
        padding: 4px 8px;
        border-radius: 4px;
        font-size: 0.85rem;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)


# Initialize Session State
if "raw_df" not in st.session_state:
    st.session_state.raw_df = None
if "df" not in st.session_state:
    st.session_state.df = None
if "cleaning_log" not in st.session_state:
    st.session_state.cleaning_log = []
if "sql_engine" not in st.session_state:
    st.session_state.sql_engine = SQLEngine()
if "last_query" not in st.session_state:
    st.session_state.last_query = ""
if "query_result" not in st.session_state:
    st.session_state.query_result = None
if "query_explanation" not in st.session_state:
    st.session_state.query_explanation = ""


# Sidebar: Data Source & AI Configuration
with st.sidebar:
    st.title("📈 AI Data Analyst")
    st.caption("Automated Data Hygiene, Text-to-SQL & Executive Insights")
    st.markdown("---")

    # 1. Dataset Selection
    st.subheader("1. Select Dataset")
    dataset_option = st.selectbox(
        "Choose data source:",
        ["E-Commerce Retail Sales", "Employee Attrition (HR)", "Upload Custom File (CSV/Excel)"]
    )

    loaded_df = None
    if dataset_option == "E-Commerce Retail Sales":
        path = "datasets/ecommerce_sales.csv"
        if os.path.exists(path):
            loaded_df = pd.read_csv(path)
    elif dataset_option == "Employee Attrition (HR)":
        path = "datasets/employee_attrition.csv"
        if os.path.exists(path):
            loaded_df = pd.read_csv(path)
    else:
        uploaded_file = st.file_uploader("Upload CSV or Excel file", type=["csv", "xlsx", "xls"])
        if uploaded_file is not None:
            if uploaded_file.name.endswith(".csv"):
                loaded_df = pd.read_csv(uploaded_file)
            else:
                loaded_df = pd.read_excel(uploaded_file)

    # Sync into session state if changed
    if loaded_df is not None:
        if st.session_state.raw_df is None or not st.session_state.raw_df.equals(loaded_df):
            st.session_state.raw_df = loaded_df.copy()
            st.session_state.df = loaded_df.copy()
            st.session_state.cleaning_log = []
            st.session_state.sql_engine.register_dataframe(st.session_state.df, "dataset")

    st.markdown("---")
    # 2. AI Model Settings
    st.subheader("2. AI Settings")
    provider = st.selectbox("LLM Provider", ["Demo / Offline Mode", "Gemini API", "OpenAI API"])
    api_key = None
    if provider == "Gemini API":
        raw_key = st.text_input("Gemini API Key", type="password", value=os.environ.get("GEMINI_API_KEY", ""))
        api_key = raw_key.strip().strip('"').strip("'") if raw_key else None
        if api_key and not api_key.startswith("AIza"):
            st.warning("⚠️ Warning: Google Gemini API keys typically start with 'AIza...'. Double-check your copied key.")
    elif provider == "OpenAI API":
        raw_key = st.text_input("OpenAI API Key", type="password", value=os.environ.get("OPENAI_API_KEY", ""))
        api_key = raw_key.strip().strip('"').strip("'") if raw_key else None

    st.markdown("---")
    st.info("💡 **Portfolio Tip:** Recruiters can test this app immediately using the pre-loaded datasets without an API key.")


# Main Application Body
df = st.session_state.df

if df is None:
    st.warning("👈 Please select or upload a dataset from the sidebar to begin.")
    st.stop()

# Ensure SQL Engine has the latest DataFrame
st.session_state.sql_engine.register_dataframe(df, "dataset")

# Header Overview
col_t1, col_t2 = st.columns([3, 1])
with col_t1:
    st.header("Executive Data Dashboard")
    st.caption(f"Active Dataset: **{df.shape[0]:,} rows** × **{df.shape[1]} columns**")
with col_t2:
    if st.button("🔄 Reset to Raw Data", use_container_width=True):
        st.session_state.df = st.session_state.raw_df.copy()
        st.session_state.cleaning_log = []
        st.session_state.sql_engine.register_dataframe(st.session_state.df, "dataset")
        st.rerun()

# Navigation Tabs
tab_cleaning, tab_kpi, tab_ai_sql, tab_powerbi, tab_report = st.tabs([
    "🏥 Data Hygiene & Cleaning",
    "📊 Executive KPI Summary",
    "💬 AI Analyst & SQL Console",
    "📊 Power BI Studio (Live & DAX)",
    "📗 Export Cleaned Excel Workbook"
])


# =========================================================================
# TAB 1: DATA HYGIENE & CLEANING
# =========================================================================
with tab_cleaning:
    st.subheader("Automated Data Quality & Health Audit")
    
    health_score, report = DataCleaner.calculate_health_score(df)

    # Health score banner
    col_sc, col_m1, col_m2, col_m3 = st.columns(4)
    with col_sc:
        score_color = "green" if health_score >= 85 else "orange" if health_score >= 60 else "red"
        st.metric("Data Health Score", f"{health_score}/100", delta=f"{health_score - 100} pts", delta_color="inverse")
    with col_m1:
        st.metric("Missing Cells", f"{report['missing_cells']:,}", f"{report['missing_pct']}% of total")
    with col_m2:
        st.metric("Duplicate Rows", f"{report['duplicate_rows']:,}", f"{report['duplicate_pct']}% of records")
    with col_m3:
        st.metric("Outliers Detected", f"{report['outlier_count']:,}", f"{len(report['outliers_per_col'])} numeric cols")

    st.markdown("---")

    col_clean_left, col_clean_right = st.columns([1, 1])

    with col_clean_left:
        st.markdown("#### 🛠️ Interactive Cleaning Pipeline")
        clean_dups = st.checkbox("Remove exact duplicate rows", value=True)
        impute_num = st.selectbox("Impute Missing Numeric Values", ["median", "mean", "zero", "drop"])
        impute_cat = st.selectbox("Impute Missing Categorical Values", ["mode", "unknown", "drop"])
        clean_hdrs = st.checkbox("Standardize Column Names (snake_case)", value=False)

        if st.button("🚀 Apply Cleaning Transformations", type="primary", use_container_width=True):
            cleaned_df, logs = DataCleaner.auto_clean_dataset(
                df,
                drop_duplicates=clean_dups,
                impute_numeric=impute_num,
                impute_categorical=impute_cat,
                clean_headers=clean_hdrs
            )
            st.session_state.df = cleaned_df
            st.session_state.cleaning_log.extend(logs)
            st.session_state.sql_engine.register_dataframe(cleaned_df, "dataset")
            st.success("Data cleaning transformations applied successfully!")
            st.rerun()

        if st.session_state.cleaning_log:
            st.markdown("##### 📝 Pipeline Execution Log:")
            for log_entry in st.session_state.cleaning_log:
                st.write(f"- {log_entry}")

    with col_clean_right:
        st.markdown("#### 🔍 Column-by-Column Profiling")
        summary_table = DataCleaner.get_column_summary(df)
        st.dataframe(summary_table, use_container_width=True, height=280)

        if report["outliers_per_col"]:
            with st.expander("⚠️ View Outlier Distribution Details"):
                for col_name, o_info in report["outliers_per_col"].items():
                    st.write(f"- **{col_name}**: {o_info['count']} outliers ({o_info['pct']}%), Bounds: [{o_info['lower_bound']}, {o_info['upper_bound']}]")


# =========================================================================
# TAB 2: EXECUTIVE KPI SUMMARY
# =========================================================================
with tab_kpi:
    st.subheader("Business Metrics & Automated Analysis")

    kpis = ExecutiveSummaryEngine.extract_key_metrics(df)
    if kpis:
        st.markdown("#### 📌 Key Performance Indicators (KPIs)")
        kpi_cols = st.columns(len(kpis))
        for idx, k in enumerate(kpis):
            with kpi_cols[idx]:
                st.metric(
                    label=k["column"].replace("_", " ").title(),
                    value=f"{k['total']:,}",
                    help=f"Avg: {k['average']:,} | Median: {k['median']:,} | Min: {k['min']:,} | Max: {k['max']:,}"
                )

    st.markdown("---")

    col_pareto, col_narrative = st.columns([1, 1])

    with col_pareto:
        st.markdown("#### 🎯 Pareto Concentration (80/20 Rule)")
        pareto = ExecutiveSummaryEngine.calculate_pareto(df)
        if pareto:
            st.info(
                f"**High Concentration Detected:** Top **{pareto['top_categories_count']}** of "
                f"**{pareto['total_categories']}** `{pareto['category_column']}` categories generate "
                f"**{pareto['cumulative_share_pct']}%** of total `{pareto['metric_column']}`."
            )
            drivers_df = pd.DataFrame(pareto["top_drivers"])
            drivers_df["share"] = drivers_df["share"].round(2).astype(str) + "%"
            st.dataframe(drivers_df, use_container_width=True)
        else:
            st.write("No strong categorical concentration identified.")

    with col_narrative:
        st.markdown("#### 🧠 Automated Business Takeaways")
        takeaways = ExecutiveSummaryEngine.generate_narrative_takeaways(df)
        for t in takeaways:
            st.markdown(f"- {t}")

    st.markdown("---")
    st.markdown("#### 🔍 Interactive Visual Explorations")
    auto_fig = Visualizer.auto_chart(df)
    if auto_fig:
        st.plotly_chart(auto_fig, use_container_width=True)


# =========================================================================
# TAB 3: AI ANALYST & SQL CONSOLE
# =========================================================================
with tab_ai_sql:
    st.subheader("💬 Ask Your Data (Text-to-SQL Engine)")
    st.caption("Ask questions in English. The engine translates your prompt into DuckDB SQL, verifies execution, and visualizes results.")

    # Instantiate AI Engine
    active_provider = "gemini" if "Gemini" in provider else "openai" if "OpenAI" in provider else "offline"
    ai_agent = AIAgent(api_key=api_key, provider=active_provider)

    if api_key:
        st.success(f"🟢 **AI Model Active ({provider}):** Ready to answer ANY arbitrary question in natural language.")
    else:
        st.info("⚡ **Smart Offline NLP Active:** Auto-detects columns, filters, and aggregations. *(Tip: For unlimited complex queries, enter a free Gemini API key in the sidebar).*")

    # Dynamic Suggested Questions
    st.markdown("##### 💡 Suggested Questions (Click to run):")
    suggested = SQLEngine.get_suggested_queries(df)
    sugg_cols = st.columns(len(suggested))
    selected_query_from_btn = None
    for idx, s in enumerate(suggested):
        with sugg_cols[idx]:
            if st.button(s["title"], key=f"sugg_{idx}", use_container_width=True):
                selected_query_from_btn = s["query"]
                st.session_state.last_query = s["query"]

    # Input Box
    user_prompt = st.text_input(
        "Ask a business question about your data:",
        placeholder="e.g., What are the top 5 categories by sales? Or: What is the monthly revenue trend?"
    )

    run_btn = st.button("⚡ Run Analysis", type="primary")

    if run_btn and user_prompt:
        with st.spinner("Analyzing schema and generating SQL query..."):
            schema_info = st.session_state.sql_engine.get_schema_summary("dataset")
            generated_sql = ai_agent.generate_sql(user_prompt, schema_info, df)
            st.session_state.last_query = generated_sql

            if getattr(ai_agent, "last_error", None):
                st.warning(f"⚠️ API Warning: {ai_agent.last_error}. Used Smart NLP fallback.")

            # Execute Query
            res_df, err = st.session_state.sql_engine.execute_query(generated_sql)
            if err:
                st.error(f"SQL Execution Error: {err}")
                st.session_state.query_result = None
                st.session_state.query_explanation = ""
            else:
                st.session_state.query_result = res_df
                # Generate explanation
                exp = ai_agent.explain_results(user_prompt, generated_sql, res_df)
                st.session_state.query_explanation = exp

    elif selected_query_from_btn:
        res_df, err = st.session_state.sql_engine.execute_query(selected_query_from_btn)
        if err:
            st.error(f"SQL Execution Error: {err}")
            st.session_state.query_result = None
            st.session_state.query_explanation = ""
        else:
            st.session_state.query_result = res_df
            exp = ai_agent.explain_results("Query Results", selected_query_from_btn, res_df)
            st.session_state.query_explanation = exp

    # Display Query & Results
    if st.session_state.last_query:
        st.markdown("#### 📜 Generated DuckDB SQL Query")
        st.code(st.session_state.last_query, language="sql")

    if st.session_state.query_result is not None:
        res_df = st.session_state.query_result

        col_res1, col_res2 = st.columns([1, 1])

        with col_res1:
            st.markdown(f"#### 📋 Query Results ({len(res_df)} rows)")
            st.dataframe(res_df, use_container_width=True)

            if st.session_state.query_explanation:
                st.markdown("#### 💡 Analyst Insights & Recommendations")
                st.markdown(st.session_state.query_explanation)

        with col_res2:
            st.markdown("#### 📊 Interactive Visualization")
            chart_fig = Visualizer.auto_chart(res_df)
            if chart_fig:
                st.plotly_chart(chart_fig, use_container_width=True)
            else:
                st.info("Select specific columns below to render a custom chart.")

                num_cols = res_df.select_dtypes(include=[np.number]).columns.tolist()
                all_cols = res_df.columns.tolist()
                if len(all_cols) >= 2:
                    c_type = st.selectbox("Chart Type", ["Bar", "Line", "Scatter", "Histogram"])
                    x_c = st.selectbox("X Axis", all_cols, index=0)
                    y_c = st.selectbox("Y Axis", num_cols, index=0 if num_cols else None)
                    custom_fig = Visualizer.create_custom_chart(res_df, c_type, x_c, y_c)
                    if custom_fig:
                        st.plotly_chart(custom_fig, use_container_width=True)


# =========================================================================
# TAB 4: POWER BI STUDIO & DAX GENERATOR
# =========================================================================
with tab_powerbi:
    PowerBIStudio.render_dashboard(df)


# =========================================================================
# TAB 5: DOWNLOAD CLEANED BUSINESS EXCEL WORKBOOK
# =========================================================================
with tab_report:
    st.subheader("📗 Export Cleaned Business Excel Workbook (.xlsx)")
    st.caption("Download a production-grade, multi-sheet Excel workbook ready for leadership, stakeholder reporting, and pivot tables.")

    health_score, report = DataCleaner.calculate_health_score(df)

    # 3-Sheet Preview Banner
    col_s1, col_s2, col_s3 = st.columns(3)
    with col_s1:
        st.markdown("""
        <div class="metric-card">
            <h4>📊 Sheet 1: Executive Summary</h4>
            <p>• Key KPI metrics table (Totals, Means, Medians)<br>
            • Category performance & rankings<br>
            • Formatted header styling & auto-fit columns</p>
        </div>
        """, unsafe_allow_html=True)
    with col_s2:
        st.markdown(f"""
        <div class="metric-card">
            <h4>🧼 Sheet 2: Cleaned Data</h4>
            <p>• <b>{len(df):,}</b> production-ready rows<br>
            • Duplicates purged & missing values imputed<br>
            • Frozen top header for seamless Excel scrolling</p>
        </div>
        """, unsafe_allow_html=True)
    with col_s3:
        st.markdown(f"""
        <div class="metric-card">
            <h4>🏥 Sheet 3: Data Quality Audit</h4>
            <p>• Health Score: <b>{health_score}/100</b><br>
            • Step-by-step cleaning changelog<br>
            • Complete data governance & audit trail</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # Generate Workbook
    excel_bytes = ExcelExporter.generate_workbook(
        cleaned_df=df,
        raw_df=st.session_state.raw_df,
        cleaning_logs=st.session_state.cleaning_log,
        health_score=health_score,
        report=report
    )

    st.download_button(
        label="📥 Download Cleaned Business Excel Workbook (.xlsx)",
        data=excel_bytes,
        file_name="Cleaned_Business_Analysis.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
        use_container_width=True
    )

    # -------------------------------------------------------------
    # AI CUSTOM EXCEL COPILOT (ON-DEMAND TRANSFORMATION)
    # -------------------------------------------------------------
    st.markdown("---")
    st.markdown("### ✨ AI Custom Excel Copilot (Transform On Demand)")
    st.caption("Tell the AI exactly what transformations, selective cleaning, or cell highlighting you want on your spreadsheet.")

    if "custom_excel_prompt" not in st.session_state:
        st.session_state.custom_excel_prompt = ""

    # Quick prompt shortcuts
    col_p1, col_p2, col_p3, col_p4 = st.columns(4)
    with col_p1:
        if st.button("🧹 Only drop duplicates", use_container_width=True):
            st.session_state.custom_excel_prompt = "Only remove duplicates"
    with col_p2:
        if st.button("🟢 Highlight top 5 in green", use_container_width=True):
            st.session_state.custom_excel_prompt = "Highlight top 5 sales in green"
    with col_p3:
        if st.button("🔴 Highlight losses in red", use_container_width=True):
            st.session_state.custom_excel_prompt = "Highlight negative profit in red"
    with col_p4:
        if st.button("🔠 Uppercase headers", use_container_width=True):
            st.session_state.custom_excel_prompt = "Standardize column headers to uppercase"

    user_custom_instruction = st.text_input(
        "Enter your custom Excel transformation instructions:",
        value=st.session_state.custom_excel_prompt,
        placeholder="e.g., 'Only remove duplicates', 'Filter only West region and highlight top 5 sales in green', or 'Sort by profit desc'"
    )

    if st.button("⚡ Transform & Generate Custom Excel Sheet", type="secondary"):
        if user_custom_instruction.strip():
            with st.spinner("Processing custom Excel transformations & formatting..."):
                source_df = st.session_state.raw_df if st.session_state.raw_df is not None else df
                custom_bytes, action_logs, err = ExcelCustomizer.process_custom_request(
                    df=source_df,
                    instruction=user_custom_instruction,
                    api_key=api_key,
                    provider=active_provider
                )
                if err:
                    st.error(err)
                elif custom_bytes:
                    st.success("✅ Custom Excel transformations applied successfully!")
                    st.markdown("##### 📝 Actions Applied:")
                    for a in action_logs:
                        st.write(f"- {a}")
                    st.download_button(
                        label="📥 Download Custom Formatted Excel (.xlsx)",
                        data=custom_bytes,
                        file_name="Custom_Transformed_Data.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        type="primary",
                        use_container_width=True
                    )
        else:
            st.warning("Please enter an instruction or click one of the preset buttons above.")

    # Optional collapsible text summary
    with st.expander("📄 Optional: View Text Summary (Markdown)", expanded=False):
        kpis = ExecutiveSummaryEngine.extract_key_metrics(df)
        takeaways = ExecutiveSummaryEngine.generate_narrative_takeaways(df)
        report_md = f"# Executive Summary\n- Health Score: {health_score}/100\n- Total Records: {len(df):,}\n\n### Key Metrics\n"
        for k in kpis:
            report_md += f"- **{k['column']}:** Total = {k['total']:,} | Avg = {k['average']:,}\n"
        report_md += "\n### Takeaways\n"
        for t in takeaways:
            report_md += f"- {t}\n"
        st.markdown(report_md)
