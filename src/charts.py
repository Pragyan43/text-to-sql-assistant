"""Pick a sensible chart for a query result."""
import datetime as dt

import pandas as pd
import plotly.express as px


def _fix_dates(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in df.select_dtypes(include="object").columns:
        first = df[col].dropna().head(1)
        if len(first) and isinstance(first.iloc[0], (dt.date, dt.datetime)):
            df[col] = pd.to_datetime(df[col])
    return df


def numeric_columns(df: pd.DataFrame) -> list:
    return list(df.select_dtypes(include="number").columns)


def make_chart(df: pd.DataFrame, y: str = None):
    """Return a Plotly figure, or None if a chart wouldn't help."""
    if df is None or len(df) < 2:
        return None

    df = _fix_dates(df)
    nums = numeric_columns(df)
    dates = list(df.select_dtypes(include=["datetime", "datetimetz"]).columns)
    cats = [c for c in df.columns if c not in nums and c not in dates]
    if not nums:
        return None
    y = y if y in nums else nums[-1]

    if dates:
        d = dates[0]
        fig = px.line(df.sort_values(d), x=d, y=y, markers=True)
    elif cats and len(df) <= 30:
        c = cats[0]
        if len(df) > 6:  # horizontal bars read better with many labels
            fig = px.bar(df, x=y, y=c, orientation="h")
            fig.update_yaxes(categoryorder="total ascending")
        else:
            fig = px.bar(df, x=c, y=y)
    else:
        return None

    fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=380)
    return fig