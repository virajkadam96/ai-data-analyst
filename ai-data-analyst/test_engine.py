"""
Sanity tests for AI Data Analyst core engines
"""
import sys

def run_tests():
    print("Testing core imports...")
    try:
        import pandas as pd
        import numpy as np
        import duckdb
        import plotly
        print("✓ Core libraries (pandas, numpy, duckdb, plotly) imported successfully.")
    except ImportError as e:
        print(f"✗ Dependency missing: {e}")
        print("Please install requirements: pip install -r requirements.txt")
        return False

    from src.data_cleaner import DataCleaner
    from src.sql_engine import SQLEngine
    from src.executive_summary import ExecutiveSummaryEngine
    from src.visualizer import Visualizer
    from src.ai_agent import AIAgent
    from src.powerbi_studio import PowerBIStudio
    from src.excel_exporter import ExcelExporter
    from src.excel_customizer import ExcelCustomizer

    # 1. Test DataCleaner
    print("\n--- 1. Testing DataCleaner ---")
    df = pd.read_csv("datasets/ecommerce_sales.csv")
    score, report = DataCleaner.calculate_health_score(df)
    print(f"Initial Health Score: {score}/100")
    print(f"Missing cells: {report['missing_cells']}, Duplicates: {report['duplicate_rows']}, Outliers: {report['outlier_count']}")

    cleaned_df, logs = DataCleaner.auto_clean_dataset(df)
    new_score, new_report = DataCleaner.calculate_health_score(cleaned_df)
    print(f"Cleaned Health Score: {new_score}/100")
    print(f"Modifications log: {len(logs)} steps recorded.")
    assert new_score >= score, "Score should improve after cleaning"

    # 2. Test SQLEngine
    print("\n--- 2. Testing SQLEngine ---")
    engine = SQLEngine()
    engine.register_dataframe(df, "dataset")
    res_df, err = engine.execute_query("SELECT Category, ROUND(SUM(Sales), 2) as total_sales FROM dataset GROUP BY Category ORDER BY total_sales DESC;")
    assert err is None, f"SQL failed: {err}"
    print(f"DuckDB aggregation result:\n{res_df}")

    # 3. Test ExecutiveSummaryEngine
    print("\n--- 3. Testing ExecutiveSummaryEngine ---")
    kpis = ExecutiveSummaryEngine.extract_key_metrics(df)
    print(f"Extracted KPIs: {[k['column'] for k in kpis]}")
    pareto = ExecutiveSummaryEngine.calculate_pareto(df)
    if pareto:
        print(f"Pareto analysis: Top {pareto['top_categories_count']} categories drive {pareto['cumulative_share_pct']}% of {pareto['metric_column']}")

    # 4. Test Visualizer
    print("\n--- 4. Testing Visualizer ---")
    fig = Visualizer.auto_chart(res_df)
    assert fig is not None, "Visualizer should produce a Plotly figure"
    print("✓ Plotly chart created successfully.")

    # 5. Test AI Agent Offline Mode
    print("\n--- 5. Testing AI Agent (Fallback Mode) ---")
    agent = AIAgent()
    sql = agent.generate_sql("Show top 5 sales", engine.get_schema_summary(), df)
    print(f"Generated SQL 1: {sql}")
    
    # Test specific user query: "order id or customer that make payment online"
    sql_user = agent.generate_sql("order id or name of customer that make payment online", engine.get_schema_summary(), df)
    print(f"Generated SQL for user query: {sql_user}")
    assert "Order_ID" in sql_user, "Should identify Order_ID column"
    assert "Customer_ID" in sql_user, "Should identify Customer_ID column"
    assert "Payment_Mode" in sql_user, "Should identify Payment_Mode filter"
    
    # Execute query to verify DuckDB runs it without error!
    user_res_df, user_err = engine.execute_query(sql_user)
    assert user_err is None, f"Query execution failed: {user_err}"
    print(f"✓ User query executed successfully! Found {len(user_res_df)} matching online payment records.")

    # 6. Test PowerBIStudio DAX generation
    print("\n--- 6. Testing PowerBIStudio DAX Generator ---")
    dax = PowerBIStudio._build_dax_code(df, "Sales", "Profit", ["Order_Date"])
    assert "Total Sales = SUM('dataset'[Sales])" in dax
    assert "Profit Margin % = DIVIDE([Total Profit], [Total Sales], 0)" in dax
    print("✓ DAX measures generated successfully:\n" + "\n".join(dax.split("\n")[:8]))

    # 7. Test ExcelExporter
    print("\n--- 7. Testing ExcelExporter (Multi-Sheet Workbook) ---")
    wb_bytes = ExcelExporter.generate_workbook(
        cleaned_df=cleaned_df,
        raw_df=df,
        cleaning_logs=logs,
        health_score=new_score,
        report=new_report
    )
    assert len(wb_bytes) > 1000, "Excel workbook bytes should be generated"
    # 8. Test ExcelCustomizer (On-Demand Copilot)
    print("\n--- 8. Testing ExcelCustomizer (Custom On-Demand Copilot) ---")
    custom_bytes, c_logs, c_err = ExcelCustomizer.process_custom_request(
        df=df,
        instruction="Only remove duplicates and highlight top 5 sales in green"
    )
    assert c_err is None, f"Customizer failed: {c_err}"
    assert len(custom_bytes) > 1000, "Should generate valid custom excel bytes"
    print(f"✓ ExcelCustomizer Test 1 executed! Logs:\n" + "\n".join([f"  • {l}" for l in c_logs]))

    # Test user's exact instruction: "want highlight order id or name who have highest sale"
    custom_bytes2, c_logs2, c_err2 = ExcelCustomizer.process_custom_request(
        df=df,
        instruction="want highlight order id or name who have highest sale"
    )
    assert c_err2 is None, f"Customizer failed: {c_err2}"
    assert len(custom_bytes2) > 1000, "Should generate valid custom excel bytes"
    print(f"✓ ExcelCustomizer User Test ('highlight order id or name who have highest sale'):\n" + "\n".join([f"  • {l}" for l in c_logs2]))

    print("\n🎉 ALL TESTS PASSED SUCCESSFULLY!")
    return True

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
