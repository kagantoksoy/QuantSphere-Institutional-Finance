import streamlit as st
import plotly.graph_objects as go
from typing import Optional


QUANT_COLORWAY = ["#00F0FF", "#00FF9D", "#A855F7", "#F59E0B", "#FF2A85", "#38BDF8"]


def inject_futuristic_theme():
    """Injects a cyber-institutional dark glassmorphism design system into Streamlit."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600;700&display=swap');

        /* Main Canvas Background */
        .stApp {
            background: radial-gradient(circle at 12% 10%, rgba(0, 240, 255, 0.08) 0%, transparent 38%),
                        radial-gradient(circle at 88% 85%, rgba(168, 85, 247, 0.09) 0%, transparent 42%),
                        linear-gradient(180deg, #050811 0%, #080D1C 50%, #050811 100%);
            font-family: 'Inter', sans-serif;
            color: #E2E8F0;
        }

        /* Sidebar Styling */
        section[data-testid="stSidebar"] {
            background: rgba(9, 14, 28, 0.92);
            border-right: 1px solid rgba(0, 240, 255, 0.16);
            backdrop-filter: blur(16px);
        }

        /* Hero Terminal Banner */
        .quant-hero {
            background: linear-gradient(135deg, rgba(13, 22, 44, 0.85) 0%, rgba(20, 14, 42, 0.82) 100%);
            border: 1px solid rgba(0, 240, 255, 0.28);
            box-shadow: 0 0 32px rgba(0, 240, 255, 0.08), inset 0 0 24px rgba(168, 85, 247, 0.06);
            border-radius: 14px;
            padding: 1.25rem 1.6rem;
            margin-bottom: 1.2rem;
            backdrop-filter: blur(14px);
        }
        .quant-hero-badge {
            display: inline-block;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            color: #00FF9D;
            background: rgba(0, 255, 157, 0.10);
            border: 1px solid rgba(0, 255, 157, 0.35);
            padding: 3px 10px;
            border-radius: 999px;
            margin-bottom: 0.45rem;
        }
        .quant-hero-title {
            font-size: 1.75rem;
            font-weight: 700;
            background: linear-gradient(90deg, #FFFFFF 0%, #00F0FF 55%, #A855F7 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0;
            line-height: 1.2;
        }
        .quant-hero-sub {
            color: #94A3B8;
            font-size: 0.88rem;
            margin-top: 0.35rem;
        }

        /* Glassmorphic KPI Metric Cards */
        div[data-testid="stMetric"] {
            background: rgba(13, 20, 38, 0.68);
            border: 1px solid rgba(0, 240, 255, 0.20);
            border-radius: 12px;
            padding: 14px 16px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.35);
            backdrop-filter: blur(12px);
            transition: all 0.22s ease;
        }
        div[data-testid="stMetric"]:hover {
            border-color: rgba(0, 240, 255, 0.65);
            box-shadow: 0 0 22px rgba(0, 240, 255, 0.16);
            transform: translateY(-2px);
        }
        div[data-testid="stMetricLabel"] > div {
            color: #94A3B8 !important;
            font-size: 0.78rem !important;
            text-transform: uppercase;
            letter-spacing: 0.06em;
        }
        div[data-testid="stMetricValue"] > div {
            font-family: 'JetBrains Mono', monospace !important;
            color: #F8FAFC !important;
            font-weight: 700 !important;
        }

        /* Futuristic Navigation Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            background: rgba(10, 16, 32, 0.75);
            padding: 6px;
            border-radius: 12px;
            border: 1px solid rgba(148, 163, 184, 0.14);
            flex-wrap: wrap;
        }
        .stTabs [data-baseweb="tab"] {
            height: 38px;
            border-radius: 8px;
            color: #94A3B8;
            font-size: 0.82rem;
            font-weight: 600;
            padding: 0 14px;
            transition: all 0.2s ease;
        }
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, rgba(0, 240, 255, 0.18), rgba(168, 85, 247, 0.22)) !important;
            color: #00F0FF !important;
            border: 1px solid rgba(0, 240, 255, 0.45) !important;
            box-shadow: 0 0 14px rgba(0, 240, 255, 0.15);
        }

        /* Primary Action Buttons */
        .stButton > button {
            background: linear-gradient(135deg, #00C6FF 0%, #0072FF 100%);
            color: #FFFFFF;
            font-weight: 600;
            border: 1px solid rgba(0, 240, 255, 0.4);
            border-radius: 9px;
            padding: 0.5rem 1.2rem;
            box-shadow: 0 0 16px rgba(0, 198, 255, 0.25);
            transition: all 0.2s ease;
        }
        .stButton > button:hover {
            box-shadow: 0 0 24px rgba(0, 240, 255, 0.55);
            transform: translateY(-1px);
        }

        /* News Card Styling */
        .news-card {
            background: rgba(13, 20, 38, 0.65);
            border-left: 3px solid #00F0FF;
            border-top: 1px solid rgba(148, 163, 184, 0.12);
            border-right: 1px solid rgba(148, 163, 184, 0.12);
            border-bottom: 1px solid rgba(148, 163, 184, 0.12);
            border-radius: 8px;
            padding: 10px 14px;
            margin-bottom: 8px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def style_quant_figure(fig: go.Figure, title: Optional[str] = None, height: int = 430) -> go.Figure:
    """Applies a cohesive cyber-dark transparent theme to any Plotly figure."""
    layout_updates = dict(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(11, 18, 36, 0.55)",
        font=dict(family="Inter, sans-serif", color="#CBD5E1", size=12),
        colorway=QUANT_COLORWAY,
        height=height,
        margin=dict(l=20, r=20, t=48 if title else 24, b=24),
        xaxis=dict(gridcolor="rgba(148, 163, 184, 0.10)", zerolinecolor="rgba(148, 163, 184, 0.18)"),
        yaxis=dict(gridcolor="rgba(148, 163, 184, 0.10)", zerolinecolor="rgba(148, 163, 184, 0.18)"),
        legend=dict(bgcolor="rgba(9, 14, 28, 0.6)", bordercolor="rgba(148, 163, 184, 0.15)", borderwidth=1),
    )
    if title:
        layout_updates["title"] = dict(text=title, font=dict(size=15, color="#F8FAFC"))
    fig.update_layout(**layout_updates)
    return fig