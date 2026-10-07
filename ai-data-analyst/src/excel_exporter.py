"""
Corporate Excel Workbook Generator
Generates a multi-sheet, professional Excel workbook (.xlsx) complete with:
1. Executive Summary & KPIs
2. Production-Ready Cleaned Dataset
3. Data Quality Audit & Transformation Log
"""

import io
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from src.executive_summary import ExecutiveSummaryEngine
from src.data_cleaner import DataCleaner


class ExcelExporter:
    # Corporate executive styling
    HEADER_FILL = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")  # Navy Blue
    HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    TITLE_FONT = Font(name="Calibri", size=14, bold=True, color="1E3A8A")
    BOLD_FONT = Font(name="Calibri", size=11, bold=True)
    REGULAR_FONT = Font(name="Calibri", size=11)
    
    THIN_BORDER = Border(
        left=Side(style='thin', color='E2E8F0'),
        right=Side(style='thin', color='E2E8F0'),
        top=Side(style='thin', color='E2E8F0'),
        bottom=Side(style='thin', color='E2E8F0')
    )

    @classmethod
    def generate_workbook(
        cls,
        cleaned_df: pd.DataFrame,
        raw_df: Optional[pd.DataFrame] = None,
        cleaning_logs: Optional[List[str]] = None,
        health_score: int = 100,
        report: Optional[Dict[str, Any]] = None
    ) -> bytes:
        """
        Creates an executive-grade 3-sheet Excel workbook in-memory.
        """
        output = io.BytesIO()

        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            # -------------------------------------------------------------
            # SHEET 1: EXECUTIVE SUMMARY
            # -------------------------------------------------------------
            kpis = ExecutiveSummaryEngine.extract_key_metrics(cleaned_df)
            kpi_rows = []
            for k in kpis:
                kpi_rows.append({
                    "Metric": k["column"].replace("_", " ").title(),
                    "Total Value": k["total"],
                    "Average": k["average"],
                    "Median": k["median"],
                    "Min": k["min"],
                    "Max": k["max"]
                })
            kpi_df = pd.DataFrame(kpi_rows) if kpi_rows else pd.DataFrame([{"Metric": "Total Records", "Total Value": len(cleaned_df)}])
            kpi_df.to_excel(writer, sheet_name="Executive Summary", index=False, startrow=3)

            # Category Breakdown (if available)
            cat_cols = cleaned_df.select_dtypes(include=["object", "category"]).columns.tolist()
            num_cols = cleaned_df.select_dtypes(include=[np.number]).columns.tolist()
            cat_start_row = len(kpi_df) + 7
            
            if cat_cols and num_cols:
                top_cat = cat_cols[0]
                top_num = num_cols[0]
                cat_summary = (
                    cleaned_df.groupby(top_cat)[top_num]
                    .agg(["sum", "mean", "count"])
                    .reset_index()
                    .rename(columns={
                        "sum": f"Total {top_num}",
                        "mean": f"Avg {top_num}",
                        "count": "Record Count"
                    })
                    .sort_values(by=f"Total {top_num}", ascending=False)
                    .head(15)
                )
                cat_summary.to_excel(writer, sheet_name="Executive Summary", index=False, startrow=cat_start_row)

            # -------------------------------------------------------------
            # SHEET 2: CLEANED DATA
            # -------------------------------------------------------------
            cleaned_df.to_excel(writer, sheet_name="Cleaned Data", index=False)

            # -------------------------------------------------------------
            # SHEET 3: DATA QUALITY AUDIT
            # -------------------------------------------------------------
            raw_len = len(raw_df) if raw_df is not None else len(cleaned_df)
            audit_metrics = [
                {"Audit Dimension": "Data Health Score", "Status / Value": f"{health_score}/100"},
                {"Audit Dimension": "Raw Ingested Records", "Status / Value": f"{raw_len:,}"},
                {"Audit Dimension": "Cleaned Production Records", "Status / Value": f"{len(cleaned_df):,}"},
                {"Audit Dimension": "Duplicates Removed", "Status / Value": f"{raw_len - len(cleaned_df):,}" if raw_df is not None else "0"},
                {"Audit Dimension": "Total Attributes / Columns", "Status / Value": f"{cleaned_df.shape[1]}"},
            ]
            if report:
                audit_metrics.append({"Audit Dimension": "Identified Outliers", "Status / Value": f"{report.get('outlier_count', 0):,}"})
                audit_metrics.append({"Audit Dimension": "Remaining Missing Cells", "Status / Value": f"{report.get('missing_cells', 0):,}"})

            audit_df = pd.DataFrame(audit_metrics)
            audit_df.to_excel(writer, sheet_name="Data Quality Audit", index=False, startrow=3)

            # Cleaning Log table
            log_start_row = len(audit_df) + 7
            if cleaning_logs:
                log_df = pd.DataFrame([{"Step": idx + 1, "Transformation Applied": log} for idx, log in enumerate(cleaning_logs)])
            else:
                log_df = pd.DataFrame([{"Step": 1, "Transformation Applied": "Dataset validated clean; no imputation required."}])
            log_df.to_excel(writer, sheet_name="Data Quality Audit", index=False, startrow=log_start_row)

        # -------------------------------------------------------------
        # STYLING & FORMATTING WORKBOOK (openpyxl)
        # -------------------------------------------------------------
        output.seek(0)
        wb = openpyxl.load_workbook(output)

        # Style Sheet 1: Executive Summary
        ws1 = wb["Executive Summary"]
        ws1["A1"] = "EXECUTIVE BUSINESS SUMMARY"
        ws1["A1"].font = cls.TITLE_FONT
        ws1["A3"] = "KEY PERFORMANCE INDICATORS (KPIs)"
        ws1["A3"].font = cls.BOLD_FONT

        if cat_cols and num_cols:
            ws1.cell(row=cat_start_row, column=1, value=f"PERFORMANCE BY {top_cat.upper()}").font = cls.BOLD_FONT

        cls._style_sheet(ws1, [4, cat_start_row + 1] if cat_cols and num_cols else [4])

        # Style Sheet 2: Cleaned Data
        ws2 = wb["Cleaned Data"]
        cls._style_sheet(ws2, [1])
        ws2.freeze_panes = "A2"

        # Style Sheet 3: Data Quality Audit
        ws3 = wb["Data Quality Audit"]
        ws3["A1"] = "DATA QUALITY & HYGIENE AUDIT REPORT"
        ws3["A1"].font = cls.TITLE_FONT
        ws3["A3"] = "QUALITY BENCHMARKS"
        ws3["A3"].font = cls.BOLD_FONT
        ws3.cell(row=log_start_row, column=1, value="TRANSFORMATION CHANGELOG").font = cls.BOLD_FONT

        cls._style_sheet(ws3, [4, log_start_row + 1])

        final_buffer = io.BytesIO()
        wb.save(final_buffer)
        final_buffer.seek(0)
        return final_buffer.getvalue()

    @classmethod
    def _style_sheet(cls, ws, header_rows: List[int]):
        """Applies professional fonts, fills, borders, and auto-adjusted column widths."""
        for row in ws.iter_rows():
            for cell in row:
                cell.font = cls.REGULAR_FONT
                if cell.value is not None:
                    cell.border = cls.THIN_BORDER

        # Format specified header rows
        for h_row in header_rows:
            for cell in ws[h_row]:
                if cell.value is not None:
                    cell.fill = cls.HEADER_FILL
                    cell.font = cls.HEADER_FONT
                    cell.alignment = Alignment(horizontal="center", vertical="center")

        # Auto-fit column widths
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                if cell.value is not None:
                    val_str = str(cell.value)
                    max_len = max(max_len, len(val_str))
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)
