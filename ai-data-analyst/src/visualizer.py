"""
Smart Data Visualization Engine
Generates interactive, publication-ready Plotly charts automatically
based on query results and data shapes.
"""

from typing import Optional, Tuple
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go


class Visualizer:
    TEMPLATE = "plotly_white"
    COLOR_SEQUENCE = ["#3B82F6", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#EC4899", "#14B8A6"]

    @classmethod
    def auto_chart(cls, df: pd.DataFrame, title: str = "Query Result Visualization") -> Optional[go.Figure]:
        """
        Infers the most appropriate chart type from DataFrame dimensions and types.
        """
        if df.empty or len(df.columns) < 2:
            # If 1 numeric column, show distribution
            if len(df.columns) == 1 and pd.api.types.is_numeric_dtype(df.iloc[:, 0]):
                col = df.columns[0]
                fig = px.histogram(
                    df, x=col,
                    title=f"Distribution of {col}",
                    template=cls.TEMPLATE,
                    color_discrete_sequence=cls.COLOR_SEQUENCE
                )
                return cls._polish_layout(fig)
            return None

        # Detect column types
        date_cols = [c for c in df.columns if "date" in str(c).lower() or pd.api.types.is_datetime64_any_dtype(df[c])]
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = [c for c in df.columns if c not in numeric_cols and c not in date_cols]

        # Scenario 1: Time Series (Date + Numeric)
        if date_cols and numeric_cols:
            date_col = date_cols[0]
            val_col = numeric_cols[0]
            # Sort chronologically
            temp_df = df.sort_values(by=date_col)
            fig = px.line(
                temp_df, x=date_col, y=val_col,
                title=f"Trend of {val_col} over Time",
                markers=True,
                template=cls.TEMPLATE,
                color_discrete_sequence=cls.COLOR_SEQUENCE
            )
            return cls._polish_layout(fig)

        # Scenario 2: Categorical + Numeric
        if categorical_cols and numeric_cols:
            cat_col = categorical_cols[0]
            val_col = numeric_cols[0]

            # Donut chart if small category count (<= 6) and non-negative
            if df[cat_col].nunique() <= 6 and (df[val_col] >= 0).all():
                fig = px.pie(
                    df, names=cat_col, values=val_col, hole=0.45,
                    title=f"Share of {val_col} by {cat_col}",
                    template=cls.TEMPLATE,
                    color_discrete_sequence=cls.COLOR_SEQUENCE
                )
                return cls._polish_layout(fig)
            else:
                # Bar chart
                temp_df = df.sort_values(by=val_col, ascending=True).tail(15)
                fig = px.bar(
                    temp_df, x=val_col, y=cat_col, orientation="h",
                    title=f"{val_col} by {cat_col}",
                    template=cls.TEMPLATE,
                    color_discrete_sequence=cls.COLOR_SEQUENCE
                )
                return cls._polish_layout(fig)

        # Scenario 3: 2 Numeric columns (Correlation/Scatter)
        if len(numeric_cols) >= 2 and not categorical_cols:
            x_col = numeric_cols[0]
            y_col = numeric_cols[1]
            fig = px.scatter(
                df, x=x_col, y=y_col,
                title=f"{y_col} vs {x_col}",
                template=cls.TEMPLATE,
                color_discrete_sequence=cls.COLOR_SEQUENCE
            )
            return cls._polish_layout(fig)

        return None

    @classmethod
    def create_custom_chart(
        cls,
        df: pd.DataFrame,
        chart_type: str,
        x_col: str,
        y_col: Optional[str] = None,
        color_col: Optional[str] = None
    ) -> Optional[go.Figure]:
        """Allows user to render specific chart types with manual axes selection."""
        try:
            if chart_type == "Bar":
                fig = px.bar(df, x=x_col, y=y_col, color=color_col, template=cls.TEMPLATE, color_discrete_sequence=cls.COLOR_SEQUENCE)
            elif chart_type == "Line":
                fig = px.line(df, x=x_col, y=y_col, color=color_col, markers=True, template=cls.TEMPLATE, color_discrete_sequence=cls.COLOR_SEQUENCE)
            elif chart_type == "Scatter":
                fig = px.scatter(df, x=x_col, y=y_col, color=color_col, template=cls.TEMPLATE, color_discrete_sequence=cls.COLOR_SEQUENCE)
            elif chart_type == "Histogram":
                fig = px.histogram(df, x=x_col, color=color_col, template=cls.TEMPLATE, color_discrete_sequence=cls.COLOR_SEQUENCE)
            elif chart_type == "Box":
                fig = px.box(df, x=x_col, y=y_col, color=color_col, template=cls.TEMPLATE, color_discrete_sequence=cls.COLOR_SEQUENCE)
            elif chart_type == "Donut" and y_col:
                fig = px.pie(df, names=x_col, values=y_col, hole=0.45, template=cls.TEMPLATE, color_discrete_sequence=cls.COLOR_SEQUENCE)
            else:
                return None
            return cls._polish_layout(fig)
        except Exception:
            return None

    @classmethod
    def _polish_layout(cls, fig: go.Figure) -> go.Figure:
        """Applies consistent typography, margin spacing, and hover layouts."""
        fig.update_layout(
            font_family="Inter, -apple-system, sans-serif",
            title_font_size=15,
            title_font_color="#1E293B",
            margin=dict(l=30, r=30, t=50, b=30),
            hoverlabel=dict(bgcolor="white", font_size=12, font_family="Inter"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        return fig
