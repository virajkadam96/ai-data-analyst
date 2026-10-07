"""
Executive Summary & Business Insights Engine
Calculates business KPIs, Pareto (80/20) concentration, and automated narrative highlights.
"""

from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np


class ExecutiveSummaryEngine:

    @staticmethod
    def extract_key_metrics(df: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        Identifies top business metrics and extracts summary statistics.
        """
        metrics = []
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        # Prioritize business-sounding columns
        priority_keywords = ["sales", "revenue", "profit", "income", "amount", "cost", "salary", "score", "churn"]
        sorted_cols = sorted(
            numeric_cols,
            key=lambda c: any(k in str(c).lower() for k in priority_keywords),
            reverse=True
        )

        for col in sorted_cols[:4]:
            series = df[col].dropna()
            if series.empty:
                continue

            total = series.sum()
            avg = series.mean()
            median = series.median()

            metrics.append({
                "column": str(col),
                "total": round(total, 2) if total > 100 else round(total, 4),
                "average": round(avg, 2),
                "median": round(median, 2),
                "min": round(series.min(), 2),
                "max": round(series.max(), 2),
            })
        return metrics

    @staticmethod
    def calculate_pareto(df: pd.DataFrame) -> Optional[Dict[str, Any]]:
        """
        Computes 80/20 concentration: checks if a small portion of categories
        drives the majority of value.
        """
        cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        if not cat_cols or not num_cols:
            return None

        # Filter categories with cardinality between 3 and 50
        viable_cats = [c for c in cat_cols if 3 <= df[c].nunique() <= 50]
        if not viable_cats:
            return None

        cat = viable_cats[0]
        num = num_cols[0]

        grouped = df.groupby(cat)[num].sum().reset_index()
        grouped = grouped.sort_values(by=num, ascending=False).reset_index(drop=True)

        total_val = grouped[num].sum()
        if total_val <= 0:
            return None

        grouped["share"] = (grouped[num] / total_val) * 100
        grouped["cum_share"] = grouped["share"].cumsum()

        # Find categories that make up ~80%
        top_80 = grouped[grouped["cum_share"] <= 80]
        count_80 = max(1, len(top_80))
        total_cats = len(grouped)
        actual_share = grouped.iloc[count_80 - 1]["cum_share"]

        return {
            "category_column": cat,
            "metric_column": num,
            "top_categories_count": count_80,
            "total_categories": total_cats,
            "pct_categories": round((count_80 / total_cats) * 100, 1),
            "cumulative_share_pct": round(actual_share, 1),
            "top_drivers": grouped.head(3)[[cat, num, "share"]].to_dict(orient="records")
        }

    @staticmethod
    def generate_narrative_takeaways(df: pd.DataFrame) -> List[str]:
        """
        Generates automated bullet-point takeaways written in executive business language.
        """
        takeaways = []
        takeaways.append(f"**Total Volume:** Ingested **{len(df):,}** records across **{df.shape[1]}** operational dimensions.")

        # Key numeric metrics
        metrics = ExecutiveSummaryEngine.extract_key_metrics(df)
        if metrics:
            top_m = metrics[0]
            takeaways.append(
                f"**Primary Metric ({top_m['column']}):** Aggregate volume is **{top_m['total']:,}** "
                f"with an average of **{top_m['average']:,}** (Median: {top_m['median']:,})."
            )

        # Pareto concentration
        pareto = ExecutiveSummaryEngine.calculate_pareto(df)
        if pareto:
            takeaways.append(
                f"**Concentration Risk (Pareto 80/20):** Top **{pareto['top_categories_count']}** of "
                f"**{pareto['total_categories']}** `{pareto['category_column']}` categories account for "
                f"**{pareto['cumulative_share_pct']}%** of total `{pareto['metric_column']}`."
            )

        # Missing data impact
        total_cells = df.shape[0] * df.shape[1]
        missing_count = int(df.isna().sum().sum())
        if missing_count > 0:
            pct = round((missing_count / total_cells) * 100, 2)
            takeaways.append(f"**Data Completeness:** Missing value rate is **{pct}%** ({missing_count} missing entries). Cleaning recommended.")
        else:
            takeaways.append("**Data Completeness:** 100% complete dataset with zero missing cells.")

        return takeaways
