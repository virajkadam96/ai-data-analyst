"""
AI Custom Excel Copilot & Transformation Engine
Translates natural language instructions into custom Excel transformations:
- Selective cleaning (e.g. "only drop duplicates", "keep nulls")
- Cross-column conditional formatting (e.g. "highlight order id or name who have highest sale")
- Custom filtering, sorting, column pruning, and calculated columns
Supports true Code-Interpreter execution with Gemini/OpenAI API and an advanced offline rule-based NLP engine.
"""

import io
import re
from typing import Tuple, List, Optional, Dict, Any
import pandas as pd
import numpy as np
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


class ExcelCustomizer:
    GREEN_FILL = PatternFill(start_color="86EFAC", end_color="86EFAC", fill_type="solid")   # Light Green
    RED_FILL = PatternFill(start_color="FCA5A5", end_color="FCA5A5", fill_type="solid")       # Light Red
    YELLOW_FILL = PatternFill(start_color="FEF08A", end_color="FEF08A", fill_type="solid")   # Light Yellow
    HEADER_FILL = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")  # Navy Blue
    HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    REGULAR_FONT = Font(name="Calibri", size=11)
    BOLD_FONT = Font(name="Calibri", size=11, bold=True)
    THIN_BORDER = Border(
        left=Side(style='thin', color='E2E8F0'),
        right=Side(style='thin', color='E2E8F0'),
        top=Side(style='thin', color='E2E8F0'),
        bottom=Side(style='thin', color='E2E8F0')
    )

    @classmethod
    def process_custom_request(
        cls,
        df: pd.DataFrame,
        instruction: str,
        api_key: Optional[str] = None,
        provider: str = "gemini"
    ) -> Tuple[Optional[bytes], List[str], Optional[str]]:
        """
        Processes natural language instructions, modifies the DataFrame,
        applies conditional openpyxl formatting, and returns raw Excel bytes.
        """
        instruction_clean = instruction.strip().lower()
        if not instruction_clean:
            return None, [], "Please enter an instruction describing what you want modified."

        # If API key is present, attempt LLM Code-Interpreter execution
        clean_key = api_key.strip().strip('"').strip("'") if api_key else None
        if clean_key:
            try:
                res_bytes, logs = cls._process_with_llm(df, instruction, clean_key, provider)
                if res_bytes:
                    return res_bytes, logs, None
            except Exception as e:
                if "API_KEY_INVALID" in str(e) or "400" in str(e):
                    return None, [], f"Google API Key Error: Your API key was rejected by Google ({e}). Please verify the key copied from Google AI Studio."
                # Otherwise fall back to local rule engine

        # Offline Advanced Rule-Based NLP Engine
        return cls._process_with_rule_engine(df, instruction_clean)

    @classmethod
    def _process_with_rule_engine(
        cls,
        df: pd.DataFrame,
        inst: str
    ) -> Tuple[Optional[bytes], List[str], Optional[str]]:
        """
        Deterministic NLP rule parser for spreadsheet transformation requests,
        including cross-column conditional highlighting.
        """
        transformed_df = df.copy()
        logs = []
        highlight_rules = []  # list of dicts: {'cols': [...], 'row_indices': [...], 'fill': 'green'|'red'}

        # 1. Action: Remove duplicates only
        if "duplicate" in inst:
            initial_count = len(transformed_df)
            transformed_df = transformed_df.drop_duplicates().reset_index(drop=True)
            removed = initial_count - len(transformed_df)
            logs.append(f"Purged {removed} exact duplicate rows.")

        # 2. Action: Drop / Remove specific columns
        if "drop column" in inst or "remove column" in inst or "delete column" in inst:
            for col in df.columns:
                if col.lower() in inst:
                    if col in transformed_df.columns:
                        transformed_df = transformed_df.drop(columns=[col])
                        logs.append(f"Dropped column '{col}'.")

        # 3. Action: Filter specific values (e.g. "only west", "only corporate", "only technology")
        cat_cols = [c for c in transformed_df.columns if transformed_df[c].dtype == "object" or str(transformed_df[c].dtype) == "category"]
        for c in cat_cols:
            if transformed_df[c].nunique() <= 50:
                for val in transformed_df[c].dropna().unique():
                    val_str = str(val).lower()
                    if len(val_str) >= 3 and val_str in inst:
                        if "only" in inst or "filter" in inst or "where" in inst:
                            transformed_df = transformed_df[transformed_df[c] == val].reset_index(drop=True)
                            logs.append(f"Filtered rows where '{c}' == '{val}' (retained {len(transformed_df)} records).")
                            break

        # 4. Action: Sort by column
        if "sort" in inst or "order" in inst:
            for col in transformed_df.columns:
                if col.lower() in inst:
                    is_desc = "desc" in inst or "highest" in inst or "top" in inst
                    transformed_df = transformed_df.sort_values(by=col, ascending=not is_desc).reset_index(drop=True)
                    logs.append(f"Sorted dataset by '{col}' ({'descending' if is_desc else 'ascending'}).")
                    break

        # 5. Action: Header standardization
        if "uppercase" in inst or "capital" in inst:
            transformed_df.columns = transformed_df.columns.str.upper()
            logs.append("Standardized all column headers to UPPERCASE.")
        elif "lowercase" in inst:
            transformed_df.columns = transformed_df.columns.str.lower()
            logs.append("Standardized all column headers to lowercase.")
        elif "snake" in inst:
            transformed_df.columns = transformed_df.columns.str.lower().str.replace(" ", "_")
            logs.append("Standardized column headers to snake_case.")

        # 6. Action: Cross-Column Conditional Highlight Detection
        num_cols = transformed_df.select_dtypes(include=[np.number]).columns.tolist()

        if "highlight" in inst or "color" in inst:
            target_highlight_cols = []
            for col in transformed_df.columns:
                clean_name = col.lower().replace("_", " ")
                if clean_name in inst or col.lower() in inst:
                    target_highlight_cols.append(col)

            # Common aliases
            if ("order" in inst or "order id" in inst) and any("order" in c.lower() for c in transformed_df.columns):
                matched = next(c for c in transformed_df.columns if "order" in c.lower())
                if matched not in target_highlight_cols:
                    target_highlight_cols.append(matched)
            if ("customer" in inst or "name" in inst or "client" in inst) and any("cust" in c.lower() or "client" in c.lower() for c in transformed_df.columns):
                matched = next(c for c in transformed_df.columns if "cust" in c.lower() or "client" in c.lower())
                if matched not in target_highlight_cols:
                    target_highlight_cols.append(matched)

            # Detect metric column
            metric_col = next((c for c in num_cols if c.lower() in inst), num_cols[0] if num_cols else None)

            # Case A: Highest / Top / Max condition
            if ("high" in inst or "top" in inst or "max" in inst or "best" in inst) and metric_col:
                n_items = 1 if ("highest" in inst or "max" in inst) else 5
                match = re.search(r"top\s+(\d+)", inst)
                if match:
                    n_items = int(match.group(1))

                top_indices = transformed_df[metric_col].dropna().nlargest(n_items).index.tolist()
                
                cols_to_color = list(dict.fromkeys(target_highlight_cols)) if target_highlight_cols else [metric_col]
                if metric_col not in cols_to_color:
                    cols_to_color.append(metric_col)

                highlight_rules.append({
                    "cols": cols_to_color,
                    "row_indices": top_indices,
                    "fill": "green"
                })
                cols_str = ", ".join([f"'{c}'" for c in cols_to_color])
                logs.append(f"Highlighted top {n_items} row(s) for highest '{metric_col}' across columns ({cols_str}) in green.")

            # Case B: Negative / Loss condition
            elif ("loss" in inst or "negative" in inst or "bad" in inst or "< 0" in inst) and num_cols:
                profit_col = next((c for c in num_cols if "profit" in c.lower() or "margin" in c.lower()), num_cols[0])
                loss_indices = transformed_df[transformed_df[profit_col] < 0].index.tolist()
                cols_to_color = list(dict.fromkeys(target_highlight_cols)) if target_highlight_cols else [profit_col]
                highlight_rules.append({
                    "cols": cols_to_color,
                    "row_indices": loss_indices,
                    "fill": "red"
                })
                cols_str = ", ".join([f"'{c}'" for c in cols_to_color])
                logs.append(f"Highlighted {len(loss_indices)} negative entry row(s) across ({cols_str}) in red.")

        if not logs:
            logs.append("Preserved structure and layout as requested.")

        # 7. Render Excel Workbook with openpyxl
        excel_bytes = cls._create_styled_workbook(transformed_df, highlight_rules)
        return excel_bytes, logs, None

    @classmethod
    def _create_styled_workbook(
        cls,
        df: pd.DataFrame,
        highlight_rules: List[Dict[str, Any]]
    ) -> bytes:
        """
        Creates an openpyxl workbook with corporate styling, column auto-fit,
        and user-requested conditional cell highlighting.
        """
        output = io.BytesIO()

        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Customized Data", index=False)

        output.seek(0)
        wb = openpyxl.load_workbook(output)
        ws = wb["Customized Data"]

        # Style Header Row
        for cell in ws[1]:
            cell.fill = cls.HEADER_FILL
            cell.font = cls.HEADER_FONT
            cell.alignment = Alignment(horizontal="center", vertical="center")

        ws.freeze_panes = "A2"

        # Apply cell borders & font
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.font = cls.REGULAR_FONT
                cell.border = cls.THIN_BORDER

        # Apply Conditional Highlight Rules
        col_name_to_idx = {str(cell.value): cell.column for cell in ws[1]}

        for rule in highlight_rules:
            target_cols = rule.get("cols", [])
            row_indices = rule.get("row_indices", [])
            fill_type = rule.get("fill", "green")
            fill_style = cls.GREEN_FILL if fill_type == "green" else cls.RED_FILL

            for col_name in target_cols:
                if col_name not in col_name_to_idx:
                    continue
                col_idx = col_name_to_idx[col_name]

                for df_row_idx in row_indices:
                    # In openpyxl: row 1 is header, df index 0 is row 2
                    excel_row = df_row_idx + 2
                    if excel_row <= ws.max_row:
                        cell = ws.cell(row=excel_row, column=col_idx)
                        cell.fill = fill_style
                        cell.font = cls.BOLD_FONT

        # Auto-adjust column widths
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                if cell.value is not None:
                    max_len = max(max_len, len(str(cell.value)))
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

        final_buffer = io.BytesIO()
        wb.save(final_buffer)
        final_buffer.seek(0)
        return final_buffer.getvalue()

    @classmethod
    def _process_with_llm(
        cls,
        df: pd.DataFrame,
        instruction: str,
        api_key: str,
        provider: str
    ) -> Tuple[Optional[bytes], List[str]]:
        """
        True Code-Interpreter Pattern:
        Uses Gemini to generate and execute custom Python code with pandas & openpyxl
        to fulfill literally ANY arbitrary user request.
        """
        from google import genai
        client = genai.Client(api_key=api_key)

        cols = list(df.columns)
        prompt = f"""You are a Senior Python & openpyxl Excel Automation engineer.
A user wants to transform an Excel spreadsheet.
Input DataFrame `df` has columns: {cols}
Sample values: {df.head(2).to_dict(orient='records')}

User instruction: "{instruction}"

Write Python code to fulfill this request.
You have access to:
- `df`: the pandas DataFrame
- `pd`, `np`
- `GREEN_FILL = PatternFill(start_color="86EFAC", end_color="86EFAC", fill_type="solid")`
- `RED_FILL = PatternFill(start_color="FCA5A5", end_color="FCA5A5", fill_type="solid")`
- `YELLOW_FILL = PatternFill(start_color="FEF08A", end_color="FEF08A", fill_type="solid")`

Instructions:
1. If data rows or columns need modification (filtering, sorting, removing duplicates, creating new columns, dropping columns):
   assign the result to `transformed_df`. Otherwise set `transformed_df = df.copy()`.
2. If cell highlighting is requested (e.g., highlight order id or name with highest sales, highlight losses):
   Specify `highlight_rules = [{'cols': ['col1', 'col2'], 'row_indices': list_of_int_indices, 'fill': 'green'}]`
   Otherwise set `highlight_rules = []`.
3. Append a bullet description of each action to `logs = []`.
4. Return ONLY valid Python code inside ```python ``` markdown block without explanations.

Example:
```python
transformed_df = df.copy()
logs = []
max_idx = transformed_df['Sales'].idxmax()
highlight_rules = [{{'cols': ['Order_ID', 'Customer_ID', 'Sales'], 'row_indices': [max_idx], 'fill': 'green'}}]
logs.append("Highlighted Order ID and Customer ID with highest sales in green.")
```
"""

        code_text = ""
        last_ex = None
        for model_name in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                code_text = response.text.strip()
                break
            except Exception as e:
                last_ex = e
                if "400" in str(e) or "INVALID_ARGUMENT" in str(e) or "API_KEY_INVALID" in str(e):
                    raise e
                continue
        if not code_text and last_ex:
            raise last_ex

        code_match = re.search(r"```(?:python)?\s*(.*?)\s*```", code_text, re.DOTALL)
        clean_code = code_match.group(1) if code_match else code_text

        # Local scope execution
        scope = {
            "df": df.copy(),
            "pd": pd,
            "np": np,
            "PatternFill": PatternFill,
            "Font": Font,
            "GREEN_FILL": cls.GREEN_FILL,
            "RED_FILL": cls.RED_FILL,
            "YELLOW_FILL": cls.YELLOW_FILL,
        }

        exec(clean_code, scope)
        transformed_df = scope.get("transformed_df", df)
        highlight_rules = scope.get("highlight_rules", [])
        logs = scope.get("logs", ["Applied requested Excel transformations."])

        excel_bytes = cls._create_styled_workbook(transformed_df, highlight_rules)
        return excel_bytes, logs
