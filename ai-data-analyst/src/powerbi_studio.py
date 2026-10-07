"""
Power BI Studio & Executive Dashboard Engine
Renders a coordinated multi-visual Power BI dashboard experience,
generates dynamic DAX measures, and embeds interactive Power BI reports.
"""

from typing import Dict, Any, List, Optional
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go


class PowerBIStudio:
    # Power BI signature branding palette
    PBI_THEME = ["#118DFF", "#12239E", "#E66C37", "#6B007B", "#E044A7", "#744EC2", "#D9B300", "#D64550"]

    @classmethod
    def render_dashboard(cls, df: pd.DataFrame):
        """
        Renders the complete Power BI experience:
        - Interactive Slicers
        - 4 Top KPI Cards
        - 4-Quadrant Coordinated Visual Grid (Line, Bar, Donut, Regional)
        - DAX Measures Generator
        - Live Microsoft Power BI Web Embed
        """
        st.subheader("📊 Power BI Executive Analytics Suite")
        st.caption("Cross-filtering, coordinated visual hierarchy, and automated DAX calculations.")

        # Identify Column Roles Dynamically
        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
        date_cols = [c for c in df.columns if "date" in str(c).lower() or pd.api.types.is_datetime64_any_dtype(df[c])]

        # Target metrics
        sales_col = next((c for c in num_cols if any(k in c.lower() for k in ["sales", "revenue", "income", "amount", "salary", "spend", "cost", "price"])), num_cols[0] if num_cols else None)
        profit_col = next((c for c in num_cols if any(k in c.lower() for k in ["profit", "gain", "margin", "bonus", "rating", "score"])), (num_cols[1] if len(num_cols) > 1 else None))
        cat_col = next((c for c in cat_cols if any(k in c.lower() for k in ["cat", "dept", "department", "type", "branch", "channel"])), cat_cols[0] if cat_cols else None)
        sub_cat_col = next((c for c in cat_cols if any(k in c.lower() for k in ["sub", "role", "item", "product", "title", "position"])), (cat_cols[1] if len(cat_cols) > 1 else None))
        region_col = next((c for c in cat_cols if any(k in c.lower() for k in ["region", "state", "city", "country", "location", "zone"])), None)
        segment_col = next((c for c in cat_cols if any(k in c.lower() for k in ["segment", "tier", "grade", "overtime", "status", "level", "group"])), None)

        # Field Mapping & Customizer Expander (Auto-detected, user can adjust anytime)
        with st.expander("⚙️ Power BI Field Mapping & Customizer (Auto-Configured)", expanded=False):
            st.caption("The engine automatically detected the best fields for your uploaded data. You can customize any field below:")
            cfg_c1, cfg_c2, cfg_c3, cfg_c4 = st.columns(4)
            with cfg_c1:
                if num_cols:
                    sales_col = st.selectbox("Primary Metric (Sum / Y-Axis)", options=num_cols, index=num_cols.index(sales_col) if sales_col in num_cols else 0)
            with cfg_c2:
                if num_cols:
                    opt_profit = [None] + num_cols
                    p_idx = opt_profit.index(profit_col) if profit_col in opt_profit else 0
                    profit_col = st.selectbox("Secondary Metric (Optional)", options=opt_profit, index=p_idx)
            with cfg_c3:
                if cat_cols:
                    cat_col = st.selectbox("Primary Category", options=cat_cols, index=cat_cols.index(cat_col) if cat_col in cat_cols else 0)
            with cfg_c4:
                all_possible_dates = date_cols + [c for c in df.columns if c not in date_cols]
                selected_date = st.selectbox("Time Axis (Optional)", options=[None] + all_possible_dates, index=1 if date_cols else 0)
                if selected_date:
                    date_cols = [selected_date]
                else:
                    date_cols = []

        # -----------------------------------------------------------------
        # 1. INTERACTIVE SLICERS (Filters)
        # -----------------------------------------------------------------
        filtered_df = df.copy()
        with st.expander("🎛️ Power BI Slicers & Filters", expanded=True):
            filter_cols = st.columns(3)
            
            # Slicer 1: Category / Dept
            if cat_col and df[cat_col].nunique() <= 30:
                with filter_cols[0]:
                    selected_cats = st.multiselect(f"Filter by {cat_col}:", options=df[cat_col].dropna().unique().tolist())
                    if selected_cats:
                        filtered_df = filtered_df[filtered_df[cat_col].isin(selected_cats)]

            # Slicer 2: Region / Location
            if region_col and df[region_col].nunique() <= 30:
                with filter_cols[1]:
                    selected_regions = st.multiselect(f"Filter by {region_col}:", options=df[region_col].dropna().unique().tolist())
                    if selected_regions:
                        filtered_df = filtered_df[filtered_df[region_col].isin(selected_regions)]

            # Slicer 3: Segment / Status
            if segment_col and df[segment_col].nunique() <= 20:
                with filter_cols[2]:
                    selected_segs = st.multiselect(f"Filter by {segment_col}:", options=df[segment_col].dropna().unique().tolist())
                    if selected_segs:
                        filtered_df = filtered_df[filtered_df[segment_col].isin(selected_segs)]

        if filtered_df.empty:
            st.warning("⚠️ No records match current slicer criteria. Reset filters.")
            return

        # -----------------------------------------------------------------
        # 2. TOP 4 POWER BI KPI CARDS
        # -----------------------------------------------------------------
        kpi1, kpi2, kpi3, kpi4 = st.columns(4)
        
        tot_sales = filtered_df[sales_col].sum() if sales_col else len(filtered_df)
        tot_profit = filtered_df[profit_col].sum() if profit_col else None
        margin_pct = (tot_profit / tot_sales * 100) if (profit_col and sales_col and tot_sales > 0) else None

        with kpi1:
            st.metric(
                label=f"Total {sales_col.replace('_', ' ').title() if sales_col else 'Records'}",
                value=f"${tot_sales:,.0f}" if sales_col else f"{tot_sales:,}"
            )
        with kpi2:
            if profit_col:
                st.metric(label=f"Total {profit_col.replace('_', ' ').title()}", value=f"${tot_profit:,.0f}")
            else:
                st.metric(label="Active Dimensions", value=f"{df.shape[1]}")
        with kpi3:
            if margin_pct is not None:
                st.metric(label="Profit Margin %", value=f"{margin_pct:.1f}%")
            else:
                st.metric(label="Filtered Records", value=f"{len(filtered_df):,}")
        with kpi4:
            st.metric(label="Total Volume", value=f"{len(filtered_df):,} rows")

        st.markdown("---")

        # -----------------------------------------------------------------
        # 3. 4-QUADRANT VISUAL GRID
        # -----------------------------------------------------------------
        row1_col1, row1_col2 = st.columns(2)

        # Visual 1: Line Chart (Monthly Trend)
        with row1_col1:
            st.markdown("##### 📈 1. Monthly Trend Analysis")
            if date_cols and sales_col:
                date_c = date_cols[0]
                temp = filtered_df.copy()
                temp["Month"] = temp[date_c].astype(str).str.slice(0, 7)
                trend_df = temp.groupby("Month")[sales_col].sum().reset_index().sort_values("Month")
                
                fig_line = px.line(
                    trend_df, x="Month", y=sales_col,
                    markers=True,
                    template="plotly_white",
                    color_discrete_sequence=[cls.PBI_THEME[0]]
                )
                fig_line.update_layout(height=320, margin=dict(l=20, r=20, t=30, b=20))
                st.plotly_chart(fig_line, use_container_width=True)
            elif num_cols:
                # Distribution histogram if no date column
                fig_hist = px.histogram(
                    filtered_df, x=sales_col,
                    template="plotly_white",
                    color_discrete_sequence=[cls.PBI_THEME[0]]
                )
                fig_hist.update_layout(height=320, margin=dict(l=20, r=20, t=30, b=20))
                st.plotly_chart(fig_hist, use_container_width=True)
            else:
                st.info("No time series or numeric dimensions available.")

        # Visual 2: Ranked Horizontal Bar Chart
        with row1_col2:
            st.markdown(f"##### 📊 2. Top Ranked ({sub_cat_col or cat_col or 'Categories'})")
            target_rank_cat = sub_cat_col or cat_col
            if target_rank_cat and sales_col:
                rank_df = (
                    filtered_df.groupby(target_rank_cat)[sales_col]
                    .sum()
                    .reset_index()
                    .sort_values(sales_col, ascending=True)
                    .tail(10)
                )
                fig_bar = px.bar(
                    rank_df, x=sales_col, y=target_rank_cat,
                    orientation="h",
                    template="plotly_white",
                    color_discrete_sequence=[cls.PBI_THEME[1]]
                )
                fig_bar.update_layout(height=320, margin=dict(l=20, r=20, t=30, b=20))
                st.plotly_chart(fig_bar, use_container_width=True)
            else:
                st.info("Need categorical and numeric column for ranking.")

        row2_col1, row2_col2 = st.columns(2)

        # Visual 3: Donut Chart
        with row2_col1:
            st.markdown(f"##### 🍩 3. Contribution Share ({segment_col or cat_col or 'Segments'})")
            target_donut = segment_col or cat_col
            if target_donut and sales_col:
                donut_df = filtered_df.groupby(target_donut)[sales_col].sum().reset_index()
                fig_donut = px.pie(
                    donut_df, names=target_donut, values=sales_col,
                    hole=0.5,
                    template="plotly_white",
                    color_discrete_sequence=cls.PBI_THEME
                )
                fig_donut.update_layout(height=320, margin=dict(l=20, r=20, t=30, b=20))
                st.plotly_chart(fig_donut, use_container_width=True)
            else:
                st.info("Need category column for share breakdown.")

        # Visual 4: Regional / Secondary Breakdown
        with row2_col2:
            st.markdown(f"##### 🗺️ 4. Breakdown by {region_col or 'Category'}")
            target_geo = region_col or (cat_cols[1] if len(cat_cols) > 1 else cat_col)
            if target_geo and sales_col:
                geo_df = filtered_df.groupby(target_geo)[sales_col].sum().reset_index().sort_values(sales_col, ascending=False)
                fig_geo = px.bar(
                    geo_df, x=target_geo, y=sales_col,
                    template="plotly_white",
                    color_discrete_sequence=[cls.PBI_THEME[2]]
                )
                fig_geo.update_layout(height=320, margin=dict(l=20, r=20, t=30, b=20))
                st.plotly_chart(fig_geo, use_container_width=True)
            else:
                st.info("Need regional/geographic column.")

        st.markdown("---")

        # -----------------------------------------------------------------
        # 4. DAX MEASURES GENERATOR
        # -----------------------------------------------------------------
        st.markdown("#### 🧮 Automated Power BI DAX Measures Generator")
        st.caption("Formulas dynamically configured for this dataset's exact columns. Copy and paste into Power BI Desktop:")

        dax_code = cls._build_dax_code(df, sales_col, profit_col, date_cols)
        st.code(dax_code, language="sql")

        # -----------------------------------------------------------------
        # 5. OPTIONAL: EXTERNAL POWER BI REPORT EMBED
        # -----------------------------------------------------------------
        st.markdown("---")
        with st.expander("🌐 Optional: Embed an External Published Power BI Report (iframe)", expanded=False):
            st.caption("If you published a report from Power BI Desktop to Power BI Service (powerbi.com), you can embed its 'Publish to Web' URL here:")
            custom_embed = st.text_input(
                "Paste your Power BI 'Publish to Web' Embed URL:",
                value="",
                placeholder="https://app.powerbi.com/view?r=..."
            )
            if custom_embed.strip():
                st.components.v1.iframe(
                    src=custom_embed.strip(),
                    height=540,
                    scrolling=True
                )
            else:
                st.info("Paste your published Power BI URL above to view it inside this tab, or use the interactive charts above which are already connected to your uploaded file.")

        # -----------------------------------------------------------------
        # 6. EXPORT POWER BI READY DATASET
        # -----------------------------------------------------------------
        st.markdown("---")
        col_down1, col_down2 = st.columns([2, 1])
        with col_down1:
            st.markdown("##### 📥 Export Cleaned Dataset for Power BI Desktop")
            st.write("Ready to drag-and-drop into Power BI with consistent headers, imputed nulls, and deduplicated records.")
        with col_down2:
            csv_data = filtered_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="Download CSV for Power BI (.csv)",
                data=csv_data,
                file_name="powerbi_cleaned_dataset.csv",
                mime="text/csv",
                type="primary",
                use_container_width=True
            )

    @classmethod
    def _build_dax_code(cls, df: pd.DataFrame, sales_col: Optional[str], profit_col: Optional[str], date_cols: List[str]) -> str:
        """Constructs production-standard DAX code snippets."""
        table_name = "dataset"
        dax = []
        dax.append("// =================================================")
        dax.append("// 1. BASE MEASURES")
        dax.append("// =================================================")

        if sales_col:
            dax.append(f"Total {sales_col} = SUM('{table_name}'[{sales_col}])")
            dax.append(f"Average {sales_col} = AVERAGE('{table_name}'[{sales_col}])")

        if profit_col:
            dax.append(f"Total {profit_col} = SUM('{table_name}'[{profit_col}])")

        if sales_col and profit_col:
            dax.append(f"Profit Margin % = DIVIDE([Total {profit_col}], [Total {sales_col}], 0)")

        dax.append(f"Total Transactions = COUNTROWS('{table_name}')")

        dax.append("\n// =================================================")
        dax.append("// 2. TIME INTELLIGENCE (Requires Date Table)")
        dax.append("// =================================================")
        if sales_col:
            dax.append(f"{sales_col} MTD = TOTALMTD([Total {sales_col}], 'Calendar'[Date])")
            dax.append(f"{sales_col} YTD = TOTALYTD([Total {sales_col}], 'Calendar'[Date])")
            dax.append(f"{sales_col} SPLY = CALCULATE([Total {sales_col}], SAMEPERIODLASTYEAR('Calendar'[Date]))")
            dax.append(f"YoY Growth % = DIVIDE([Total {sales_col}] - [{sales_col} SPLY], [{sales_col} SPLY], 0)")

        dax.append("\n// =================================================")
        dax.append("// 3. PARETO & CUMULATIVE SHARE")
        dax.append("// =================================================")
        if sales_col:
            dax.append(f"Cumulative {sales_col} % = \nVAR CurrentTotal = [Total {sales_col}]\nVAR AllTotal = CALCULATE([Total {sales_col}], ALLSELECTED('{table_name}'))\nRETURN DIVIDE(CurrentTotal, AllTotal, 0)")

        return "\n".join(dax)
