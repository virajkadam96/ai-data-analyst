"""
Data Hygiene & Quality Engine
Provides comprehensive data profiling, hygiene health score, outlier detection,
and interactive/automated data cleaning pipelines.
"""

from typing import Dict, Any, List, Tuple
import pandas as pd
import numpy as np


class DataCleaner:
    def __init__(self):
        pass

    @staticmethod
    def calculate_health_score(df: pd.DataFrame) -> Tuple[int, Dict[str, Any]]:
        """
        Calculates an overall Data Health Score (0 - 100) based on:
        - Missing value percentage
        - Duplicate rows
        - Outliers in numerical fields
        - Column naming hygiene
        """
        if df.empty:
            return 0, {}

        total_cells = df.shape[0] * df.shape[1]
        missing_cells = int(df.isna().sum().sum())
        missing_pct = (missing_cells / total_cells) * 100 if total_cells > 0 else 0

        dup_count = int(df.duplicated().sum())
        dup_pct = (dup_count / len(df)) * 100 if len(df) > 0 else 0

        # Calculate outlier percentage across numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        total_outliers = 0
        outliers_per_col = {}

        for col in numeric_cols:
            clean_series = df[col].dropna()
            if len(clean_series) > 4:
                q1 = clean_series.quantile(0.25)
                q3 = clean_series.quantile(0.75)
                iqr = q3 - q1
                if iqr > 0:
                    lower_bound = q1 - 1.5 * iqr
                    upper_bound = q3 + 1.5 * iqr
                    outliers = int(((clean_series < lower_bound) | (clean_series > upper_bound)).sum())
                    if outliers > 0:
                        outliers_per_col[col] = {
                            "count": outliers,
                            "pct": round((outliers / len(clean_series)) * 100, 2),
                            "lower_bound": round(lower_bound, 2),
                            "upper_bound": round(upper_bound, 2),
                        }
                        total_outliers += outliers

        outlier_pct = (total_outliers / (len(df) * max(len(numeric_cols), 1))) * 100

        # Scoring penalties:
        # Base: 100
        # Missing values: -35 max penalty
        # Duplicates: -25 max penalty
        # Outliers: -20 max penalty
        # Unclean headers: -10 max penalty
        penalty_missing = min(35.0, missing_pct * 3.5)
        penalty_dup = min(25.0, dup_pct * 5.0)
        penalty_outliers = min(20.0, outlier_pct * 2.0)

        # Header check: columns with spaces or special chars
        unclean_headers = [c for c in df.columns if " " in str(c) or not str(c).isidentifier()]
        penalty_headers = min(10.0, len(unclean_headers) * 2.0)

        raw_score = 100.0 - (penalty_missing + penalty_dup + penalty_outliers + penalty_headers)
        health_score = max(5, int(round(raw_score)))

        # Summary info
        report = {
            "health_score": health_score,
            "total_rows": len(df),
            "total_columns": df.shape[1],
            "missing_cells": missing_cells,
            "missing_pct": round(missing_pct, 2),
            "duplicate_rows": dup_count,
            "duplicate_pct": round(dup_pct, 2),
            "outlier_count": total_outliers,
            "outliers_per_col": outliers_per_col,
            "numeric_columns": numeric_cols,
            "categorical_columns": df.select_dtypes(include=["object", "category"]).columns.tolist(),
            "datetime_columns": df.select_dtypes(include=["datetime", "datetimetz"]).columns.tolist(),
            "unclean_headers": unclean_headers,
        }
        return health_score, report

    @staticmethod
    def get_column_summary(df: pd.DataFrame) -> pd.DataFrame:
        """
        Returns a concise breakdown for each column: Data Type, Non-Null Count,
        Null Count, Null %, Unique Values, and a Sample Value.
        """
        rows = []
        for col in df.columns:
            total = len(df)
            nulls = int(df[col].isna().sum())
            null_pct = round((nulls / total) * 100, 2) if total > 0 else 0
            n_unique = int(df[col].nunique(dropna=True))
            sample_val = df[col].dropna().iloc[0] if not df[col].dropna().empty else None

            rows.append({
                "Column": str(col),
                "Data Type": str(df[col].dtype),
                "Non-Null": total - nulls,
                "Nulls": nulls,
                "Null %": f"{null_pct}%",
                "Unique Values": n_unique,
                "Sample": str(sample_val) if sample_val is not None else "-"
            })
        return pd.DataFrame(rows)

    @staticmethod
    def auto_clean_dataset(
        df: pd.DataFrame,
        drop_duplicates: bool = True,
        impute_numeric: str = "median",
        impute_categorical: str = "mode",
        clean_headers: bool = False
    ) -> Tuple[pd.DataFrame, List[str]]:
        """
        Applies standardized data hygiene transforms and logs every modification made.
        """
        cleaned = df.copy()
        log = []

        # 1. Clean headers if requested
        if clean_headers:
            orig_cols = list(cleaned.columns)
            cleaned.columns = (
                cleaned.columns.str.strip()
                .str.lower()
                .str.replace(" ", "_")
                .str.replace(r"[^\w_]", "", regex=True)
            )
            changes = [f"'{o}' -> '{n}'" for o, n in zip(orig_cols, cleaned.columns) if o != n]
            if changes:
                log.append(f"Standardized column headers: {', '.join(changes[:4])}...")

        # 2. Remove duplicates
        if drop_duplicates:
            dups = int(cleaned.duplicated().sum())
            if dups > 0:
                cleaned = cleaned.drop_duplicates().reset_index(drop=True)
                log.append(f"Removed {dups} exact duplicate rows.")

        # 3. Numeric imputation
        numeric_cols = cleaned.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            null_count = int(cleaned[col].isna().sum())
            if null_count > 0:
                if impute_numeric == "median":
                    val = cleaned[col].median()
                    cleaned[col] = cleaned[col].fillna(val)
                    log.append(f"Imputed {null_count} nulls in numeric '{col}' with median ({val:.2f}).")
                elif impute_numeric == "mean":
                    val = cleaned[col].mean()
                    cleaned[col] = cleaned[col].fillna(val)
                    log.append(f"Imputed {null_count} nulls in numeric '{col}' with mean ({val:.2f}).")
                elif impute_numeric == "zero":
                    cleaned[col] = cleaned[col].fillna(0)
                    log.append(f"Imputed {null_count} nulls in numeric '{col}' with 0.")
                elif impute_numeric == "drop":
                    cleaned = cleaned.dropna(subset=[col]).reset_index(drop=True)
                    log.append(f"Dropped {null_count} rows with missing '{col}'.")

        # 4. Categorical imputation
        cat_cols = cleaned.select_dtypes(include=["object", "category"]).columns
        for col in cat_cols:
            null_count = int(cleaned[col].isna().sum())
            if null_count > 0:
                if impute_categorical == "mode":
                    mode_series = cleaned[col].mode()
                    val = mode_series.iloc[0] if not mode_series.empty else "Unknown"
                    cleaned[col] = cleaned[col].fillna(val)
                    log.append(f"Imputed {null_count} nulls in categorical '{col}' with mode ('{val}').")
                elif impute_categorical == "unknown":
                    cleaned[col] = cleaned[col].fillna("Unknown")
                    log.append(f"Imputed {null_count} nulls in categorical '{col}' with 'Unknown'.")
                elif impute_categorical == "drop":
                    cleaned = cleaned.dropna(subset=[col]).reset_index(drop=True)
                    log.append(f"Dropped {null_count} rows with missing '{col}'.")

        if not log:
            log.append("Data is already clean! No modifications were required.")

        return cleaned, log
