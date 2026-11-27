"""
MediNova - Chart helpers
Charts visualize demo laboratory values only, not clinical interpretation.
"""

import plotly.graph_objects as go

from config import COLORS


def create_lab_chart(findings, title="Lab Values Overview"):
    """Build a horizontal chart of entered values and illustrative intervals."""
    supported = [
        item for item in findings
        if item.get("status") in (
            "below_demo_range", "above_demo_range", "within_demo_range"
        )
        and item.get("low") is not None
        and item.get("high") is not None
    ]

    if not supported:
        fig = go.Figure()
        fig.add_annotation(
            text="No supported lab values to display",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
            font=dict(color=COLORS["muted"], size=14),
        )
        fig.update_layout(
            title=title,
            template="plotly_white",
            height=300,
        )
        return fig

    labels = [item["test"].replace("_", " ").title() for item in supported]
    values = [float(item["value"]) for item in supported]
    lows = [float(item["low"]) for item in supported]
    highs = [float(item["high"]) for item in supported]

    fig = go.Figure()

    # Illustrative interval shown as a shaded horizontal band.
    for index, (low, high) in enumerate(zip(lows, highs)):
        fig.add_shape(
            type="rect",
            x0=low,
            x1=high,
            y0=index - 0.28,
            y1=index + 0.28,
            fillcolor="rgba(52,126,112,0.18)",
            line=dict(width=0),
            layer="below",
        )

    fig.add_trace(
        go.Scatter(
            x=values,
            y=list(range(len(labels))),
            mode="markers+text",
            text=[f"{value:g}" for value in values],
            textposition="top center",
            marker=dict(size=12, color=COLORS["primary"]),
            name="Entered value",
            hovertemplate="%{y}<br>Value: %{x}<extra></extra>",
        )
    )

    fig.update_yaxes(
        tickmode="array",
        tickvals=list(range(len(labels))),
        ticktext=labels,
        autorange="reversed",
    )
    fig.update_layout(
        title=title,
        template="plotly_white",
        height=max(300, 90 * len(labels)),
        margin=dict(l=30, r=20, t=50, b=30),
        showlegend=False,
        xaxis_title="Value (units vary by test)",
        yaxis_title="",
    )
    return fig
