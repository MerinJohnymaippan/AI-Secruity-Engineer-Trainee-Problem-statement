"""Streamlit web dashboard integrating all three AccuKnox Python assignments."""

import logging

import streamlit as st

from ui.books_page import render_books_page
from ui.csv_import_page import render_csv_import_page
from ui.students_page import render_students_page
from ui.styles import apply_dashboard_styles, render_page_banner


def configure_logging() -> None:
    """Configure root logging for the Streamlit dashboard."""
    root_logger = logging.getLogger()
    if not root_logger.handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        )


def main() -> None:
    """Configure page settings, sidebar navigation, and active dashboard module."""
    configure_logging()

    st.set_page_config(
        page_title="Python Data Management Dashboard",
        page_icon=":bar_chart:",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    apply_dashboard_styles()
    render_page_banner()

    with st.sidebar:
        st.markdown("### Navigation")
        selected_module = st.radio(
            "Select Module",
            options=[
                "Books Management",
                "Student Performance",
                "CSV User Import",
            ],
            label_visibility="collapsed",
        )
        st.divider()
        st.markdown("#### Architecture")
        st.caption(
            "This dashboard wraps the existing CLI backend modules (`problem1_books`, "
            "`problem2_student_analysis`, `problem3_csv_import`) without duplicating "
            "API, validation, or SQLite logic."
        )

    if selected_module == "Books Management":
        render_books_page()
    elif selected_module == "Student Performance":
        render_students_page()
    else:
        render_csv_import_page()


if __name__ == "__main__":
    main()
