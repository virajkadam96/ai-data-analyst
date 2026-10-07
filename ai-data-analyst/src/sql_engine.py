"""
DuckDB SQL Execution Engine
Runs high-performance analytical SQL queries directly on pandas DataFrames.
"""

from typing import Tuple, Optional, List, Dict, Any
import duckdb
import pandas as pd
import numpy as np


class SQLEngine:
    def __init__(self):
        self.conn = duckdb.connect(database=":memory:")

    def register_dataframe(self, df: pd.DataFrame, table_name: str = "dataset"):
        """Registers a pandas dataframe as an in-memory SQL table."""
        self.conn.register(table_name, df)

    def execute_query(self, query: str) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        """
        Executes an analytical SQL query against the registered table.
        Returns (result_df, error_message).
        """
        try:
            # Basic sanity check: prevent destructive writes
            forbidden = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE"]
            upper_query = query.strip().upper()
            if any(upper_query.startswith(kw) for kw in forbidden):
                return None, "Only read-only analytical queries (SELECT, WITH) are permitted."

            result_df = self.conn.execute(query).df()
            return result_df, None
        except Exception as e:
            return None, str(e)

    def get_schema_summary(self, table_name: str = "dataset") -> str:
        """
        Generates a concise markdown schema representation with data types
        and sample values to feed into the LLM context.
        """
        try:
            info_df = self.conn.execute(f"DESCRIBE {table_name}").df()
            sample_df = self.conn.execute(f"SELECT * FROM {table_name} LIMIT 3").df()

            schema_lines = [f"Table: '{table_name}'"]
            schema_lines.append("Columns:")
            for _, row in info_df.iterrows():
                col_name = row["column_name"]
                col_type = row["column_type"]
                sample_vals = sample_df[col_name].dropna().tolist()
                samples_str = ", ".join([repr(v) for v in sample_vals[:2]])
                schema_lines.append(f"  - `{col_name}` ({col_type}): e.g. [{samples_str}]")

            return "\n".join(schema_lines)
        except Exception as e:
            return f"Error extracting schema: {e}"

    @staticmethod
    def get_suggested_queries(df: pd.DataFrame) -> List[Dict[str, str]]:
        """
        Generates 4-5 dynamic business SQL queries tailored to the dataset columns.
        """
        suggestions = []
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
        date_cols = [c for c in df.columns if "date" in str(c).lower() or "year" in str(c).lower()]

        # 1. High level overview
        suggestions.append({
            "title": "Dataset Row Count & Summary",
            "query": "SELECT COUNT(*) AS total_records FROM dataset;"
        })

        # 2. Category Aggregation
        if cat_cols and numeric_cols:
            cat = cat_cols[0]
            num = numeric_cols[0]
            suggestions.append({
                "title": f"Total {num} by {cat}",
                "query": f"""SELECT 
    {cat}, 
    ROUND(SUM({num}), 2) AS total_{num.lower()},
    ROUND(AVG({num}), 2) AS avg_{num.lower()},
    COUNT(*) AS record_count
FROM dataset
GROUP BY {cat}
ORDER BY total_{num.lower()} DESC
LIMIT 10;"""
            })

        # 3. Top 5 performers
        if numeric_cols:
            num = numeric_cols[0]
            first_col = df.columns[0]
            suggestions.append({
                "title": f"Top 5 Records by {num}",
                "query": f"""SELECT *
FROM dataset
ORDER BY {num} DESC
LIMIT 5;"""
            })

        # 4. Multi-metric breakdown
        if len(numeric_cols) >= 2 and cat_cols:
            cat = cat_cols[0]
            num1 = numeric_cols[0]
            num2 = numeric_cols[1]
            suggestions.append({
                "title": f"Cross-metric Analysis ({num1} vs {num2})",
                "query": f"""SELECT 
    {cat},
    ROUND(SUM({num1}), 2) AS total_{num1.lower()},
    ROUND(SUM({num2}), 2) AS total_{num2.lower()}
FROM dataset
GROUP BY {cat}
ORDER BY total_{num1.lower()} DESC;"""
            })

        return suggestions
