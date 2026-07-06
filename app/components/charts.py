import pandas as pd
import plotly.express as px
import streamlit as st


def render_line_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    use_container_width: bool = True,
):
    if df.empty:
        st.info(f"No data available for {title}")
        return
    fig = px.line(df, x=x, y=y, title=title)
    st.plotly_chart(fig, use_container_width=use_container_width)
