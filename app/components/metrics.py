

def render_metric_row(col1, col2, col3, snapshot):

    col1.metric(
        "USD/INR",
        f"{snapshot.usd_inr:.2f}" if snapshot.usd_inr is not None else "N/A",
    )
    col2.metric(
        "CPI (YoY)",
        f"{snapshot.cpi:.2f}" if snapshot.cpi is not None else "N/A",
    )
    col3.metric(
        "FII Net Flow",
        f"{snapshot.fii_net_flow:.2f}" if snapshot.fii_net_flow is not None else "N/A",
    )
