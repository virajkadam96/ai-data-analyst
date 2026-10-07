"""
AI Data Analyst Engine
Translates natural language questions to DuckDB SQL queries and synthesizes
query results into clear, numbers-backed business insights.
Supports Gemini API, OpenAI API, and an offline rule-based fallback mode.
"""

import os
import re
from typing import Dict, Any, Optional, Tuple
import pandas as pd


class AIAgent:
    last_error: Optional[str] = None

    def __init__(self, api_key: Optional[str] = None, provider: str = "gemini"):
        raw_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("OPENAI_API_KEY")
        self.api_key = raw_key.strip().strip('"').strip("'") if raw_key else None
        self.provider = provider.lower()
        self.last_error = None

    def generate_sql(self, user_question: str, schema_info: str, df: pd.DataFrame) -> str:
        """
        Generates a DuckDB-compliant SELECT query for the question.
        Uses LLM if API key is active, or advanced smart rule-based NLP parser.
        """
        self.last_error = None
        if self.api_key:
            try:
                if self.provider == "gemini":
                    return self._generate_sql_gemini(user_question, schema_info)
                elif self.provider == "openai":
                    return self._generate_sql_openai(user_question, schema_info)
            except Exception as e:
                self.last_error = str(e)

        return self._generate_sql_fallback(user_question, df)

    def explain_results(self, user_question: str, sql_query: str, result_df: pd.DataFrame) -> str:
        """
        Synthesizes the query results into an actionable executive summary with numbers.
        """
        if self.api_key and not result_df.empty:
            try:
                if self.provider == "gemini":
                    return self._explain_gemini(user_question, sql_query, result_df)
                elif self.provider == "openai":
                    return self._explain_openai(user_question, sql_query, result_df)
            except Exception as e:
                self.last_error = str(e)

        return self._explain_fallback(user_question, result_df)

    # ------------------ GEMINI API ------------------
    def _generate_sql_gemini(self, question: str, schema_info: str) -> str:
        from google import genai
        client = genai.Client(api_key=self.api_key)
        
        prompt = f"""You are an expert Data Analyst using DuckDB SQL.
Given the table schema below, write a single DuckDB SQL SELECT query that answers the question.
Table name is 'dataset'.
Return ONLY the raw SQL query. Do NOT use markdown code fences, do not use ```sql.

{schema_info}

User Question: {question}
SQL:"""
        last_ex = None
        for model_name in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                sql = response.text.strip()
                sql = re.sub(r"^```(sql)?", "", sql, flags=re.IGNORECASE).strip()
                sql = re.sub(r"```$", "", sql).strip()
                return sql
            except Exception as e:
                last_ex = e
                if "400" in str(e) or "INVALID_ARGUMENT" in str(e) or "API_KEY_INVALID" in str(e):
                    raise e
                continue
        if last_ex:
            raise last_ex
        return sql

    def _explain_gemini(self, question: str, sql_query: str, df: pd.DataFrame) -> str:
        from google import genai
        client = genai.Client(api_key=self.api_key)
        
        sample_data = df.head(10).to_string(index=False)
        prompt = f"""You are a Lead Business Data Analyst.
A stakeholder asked: "{question}"
SQL Query executed:
{sql_query}

Results (first 10 rows):
{sample_data}

Provide a concise, executive-level answer.
Rules:
1. Always state specific numbers, percentages, and metrics from the results.
2. Give 1 key takeaway or recommendation.
3. Keep it under 3-4 bullet points. Do not include generic fluff."""
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        return response.text.strip()

    # ------------------ OPENAI API ------------------
    def _generate_sql_openai(self, question: str, schema_info: str) -> str:
        import openai
        client = openai.OpenAI(api_key=self.api_key)
        prompt = f"""You are an expert Data Analyst using DuckDB SQL.
Write a single DuckDB SQL SELECT query for table 'dataset'.
Return ONLY the raw SQL query without markdown formatting.

{schema_info}

Question: {question}"""
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0
        )
        sql = response.choices[0].message.content.strip()
        sql = re.sub(r"^```(sql)?", "", sql, flags=re.IGNORECASE).strip()
        sql = re.sub(r"```$", "", sql).strip()
        return sql

    def _explain_openai(self, question: str, sql_query: str, df: pd.DataFrame) -> str:
        import openai
        client = openai.OpenAI(api_key=self.api_key)
        sample_data = df.head(10).to_string(index=False)
        prompt = f"""You are a Lead Data Analyst.
Stakeholder Question: "{question}"
Result table:
{sample_data}

Summarize the answer in 2-3 bullets with concrete numbers and 1 business recommendation."""
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3
        )
        return response.choices[0].message.content.strip()

    # ------------------ SMART FALLBACK ENGINE ------------------
    def _generate_sql_fallback(self, question: str, df: pd.DataFrame) -> str:
        """
        Advanced semantic rule-based NLP parser.
        Detects requested columns, WHERE conditions, aggregates, and categories.
        """
        q = question.lower()
        num_cols = df.select_dtypes(include=["number"]).columns.tolist()
        cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
        date_cols = [c for c in df.columns if "date" in str(c).lower() or "year" in str(c).lower()]

        # 1. Detect WHERE filter conditions
        where_clauses = []
        for col in cat_cols:
            if df[col].nunique() <= 50:
                unique_vals = df[col].dropna().unique()
                for val in unique_vals:
                    val_str = str(val).lower()
                    if len(val_str) >= 3 and val_str in q:
                        where_clauses.append(f"{col} = '{val}'")
                        break

        # Semantic payment filters (online vs cash)
        pay_cols = [c for c in df.columns if "pay" in c.lower() or "mode" in c.lower()]
        if pay_cols:
            p_col = pay_cols[0]
            if "online" in q or "digital" in q or "upi" in q or "card" in q:
                where_clauses.append(f"{p_col} != 'Cash on Delivery'")
            elif "cash" in q:
                where_clauses.append(f"LOWER({p_col}) LIKE '%cash%'")

        # Profit / Loss filters
        profit_cols = [c for c in num_cols if "profit" in c.lower() or "margin" in c.lower()]
        if profit_cols:
            pr_col = profit_cols[0]
            if "loss" in q or "negative" in q or "unprofitable" in q:
                where_clauses.append(f"{pr_col} < 0")
            elif "high profit" in q or "profitable" in q:
                where_clauses.append(f"{pr_col} > 0")

        # Overtime / Attrition filters
        if "overtime" in q and "OverTime" in df.columns:
            where_clauses.append("OverTime = 'Yes'")
        if ("left" in q or "attrition" in q or "resigned" in q) and "Attrition" in df.columns:
            where_clauses.append("Attrition = 'Yes'")

        where_str = f" WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        # 2. Detect requested columns
        selected_cols = []
        for col in df.columns:
            clean_name = col.lower().replace("_", " ")
            if clean_name in q or col.lower() in q:
                selected_cols.append(col)

        # Keyword mapping to column names
        if ("order" in q or "order id" in q) and any("order" in c.lower() for c in df.columns):
            matched = next(c for c in df.columns if "order" in c.lower())
            if matched not in selected_cols:
                selected_cols.append(matched)
        if ("customer" in q or "client" in q or "name" in q) and any("cust" in c.lower() or "client" in c.lower() for c in df.columns):
            matched = next(c for c in df.columns if "cust" in c.lower() or "client" in c.lower())
            if matched not in selected_cols:
                selected_cols.append(matched)
        if pay_cols and ("payment" in q or "online" in q or "cash" in q):
            if pay_cols[0] not in selected_cols:
                selected_cols.append(pay_cols[0])

        # 3. Intent: Count / Total records
        if "count" in q or "how many" in q or "total record" in q:
            return f"SELECT COUNT(*) AS total_records FROM dataset{where_str};"

        # 4. Intent: Trend over time
        if ("trend" in q or "over time" in q or "monthly" in q or "year" in q) and date_cols and num_cols:
            d_col = date_cols[0]
            val_col = next((c for c in num_cols if c.lower() in q), num_cols[0])
            return f"""SELECT 
    SUBSTRING(CAST({d_col} AS VARCHAR), 1, 7) AS month,
    ROUND(SUM({val_col}), 2) AS total_{val_col.lower()}
FROM dataset{where_str}
GROUP BY 1
ORDER BY month ASC;"""

        # 5. Intent: Top N ranking
        if "top" in q or "highest" in q or "best" in q:
            limit = 5
            match = re.search(r"top\s+(\d+)", q)
            if match:
                limit = int(match.group(1))

            target_num = next((c for c in num_cols if c.lower() in q), num_cols[0] if num_cols else None)
            target_cat = next((c for c in cat_cols if c.lower() in q or c in selected_cols), cat_cols[0] if cat_cols else None)

            if target_cat and target_num and ("by" in q or "each" in q or "per" in q):
                return f"""SELECT 
    {target_cat},
    ROUND(SUM({target_num}), 2) AS total_{target_num.lower()}
FROM dataset{where_str}
GROUP BY {target_cat}
ORDER BY total_{target_num.lower()} DESC
LIMIT {limit};"""
            elif target_num:
                cols_to_show = list(dict.fromkeys(selected_cols)) if selected_cols else ["*"]
                if target_num not in cols_to_show and "*" not in cols_to_show:
                    cols_to_show.append(target_num)
                cols_str = ", ".join(cols_to_show) if "*" not in cols_to_show else "*"
                return f"SELECT {cols_str} FROM dataset{where_str} ORDER BY {target_num} DESC LIMIT {limit};"

        # 6. Intent: Average calculation
        if "average" in q or "avg" in q or "mean" in q:
            target_num = next((c for c in num_cols if c.lower() in q), num_cols[0] if num_cols else None)
            target_cat = next((c for c in cat_cols if c.lower() in q), cat_cols[0] if cat_cols else None)
            if target_cat and target_num:
                return f"""SELECT 
    {target_cat},
    ROUND(AVG({target_num}), 2) AS avg_{target_num.lower()}
FROM dataset{where_str}
GROUP BY {target_cat}
ORDER BY avg_{target_num.lower()} DESC;"""
            elif target_num:
                return f"SELECT ROUND(AVG({target_num}), 2) AS overall_avg_{target_num.lower()} FROM dataset{where_str};"

        # 7. Intent: Specific Column Projection with or without Filter
        if selected_cols or where_clauses:
            cols_str = ", ".join(dict.fromkeys(selected_cols)) if selected_cols else "*"
            return f"SELECT {cols_str} FROM dataset{where_str} LIMIT 25;"

        # 8. Intent: Group by first category
        if cat_cols and num_cols:
            c = cat_cols[0]
            n = num_cols[0]
            return f"""SELECT 
    {c},
    ROUND(SUM({n}), 2) AS total_{n.lower()},
    ROUND(AVG({n}), 2) AS avg_{n.lower()}
FROM dataset
GROUP BY {c}
ORDER BY total_{n.lower()} DESC
LIMIT 10;"""

        return "SELECT * FROM dataset LIMIT 10;"

    def _explain_fallback(self, question: str, df: pd.DataFrame) -> str:
        """
        Deterministic, number-backed insights when offline.
        """
        if df.empty:
            return "No matching records found for this query."

        lines = [f"**Key Findings for '{question}':**"]
        if len(df) == 1:
            row = df.iloc[0].to_dict()
            details = [f"**{k}**: {v:,}" if isinstance(v, (int, float)) else f"**{k}**: {v}" for k, v in row.items()]
            lines.append("• " + " | ".join(details))
        else:
            first_col = df.columns[0]
            num_cols = df.select_dtypes(include=["number"]).columns.tolist()
            if num_cols:
                top_row = df.iloc[0]
                val = top_row[num_cols[0]]
                val_str = f"{val:,.2f}" if isinstance(val, float) else f"{val:,}"
                lines.append(f"• **Top Performer:** `{top_row[first_col]}` leads with **{val_str}** in `{num_cols[0]}`.")
                
                total_val = df[num_cols[0]].sum()
                if total_val > 0:
                    share = (val / total_val) * 100
                    lines.append(f"• **Contribution:** This accounts for **{share:.1f}%** of the query segment total ({total_val:,.2f}).")
            
            lines.append(f"• **Distribution:** Query returned **{len(df)}** grouped segments. Check the visualization chart below.")

        return "\n".join(lines)
