"""Shared styling and layout helpers for the Streamlit dashboard."""

import streamlit as st


def apply_dashboard_styles() -> None:
    """Inject clean, responsive CSS styling for cards, headers, and spacing."""
    st.markdown(
        """
        <style>
            .block-container {
                padding-top: 1.75rem;
                padding-bottom: 2.5rem;
                max-width: 1200px;
            }
            .dashboard-header {
                padding: 1.15rem 1.4rem;
                border-radius: 12px;
                background: linear-gradient(135deg, #0F2942 0%, #1B4965 100%);
                color: #FFFFFF;
                margin-bottom: 1.25rem;
                box-shadow: 0 4px 14px rgba(15, 41, 66, 0.14);
            }
            .dashboard-header h1 {
                margin: 0;
                font-size: 1.85rem;
                font-weight: 700;
                letter-spacing: -0.02em;
                color: #FFFFFF;
            }
            .dashboard-header p {
                margin: 0.35rem 0 0 0;
                font-size: 0.98rem;
                color: #D7E6F5;
            }
            div[data-testid="stMetric"] {
                background-color: #F7FAFC;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
                padding: 0.85rem 1rem;
                box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
            }
            div[data-testid="stMetricLabel"] p {
                font-weight: 600;
                color: #4A5568;
            }
            @media (max-width: 768px) {
                .dashboard-header h1 {
                    font-size: 1.4rem;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_banner() -> None:
    """Render the consistent application header banner."""
    st.markdown(
        """
        <div class="dashboard-header">
            <h1>Python Data Management Dashboard</h1>
            <p>AccuKnox Technical Assessment – Python &amp; Database</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
