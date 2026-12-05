"""Streamlit page for Module 2: Student Performance Analysis."""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import altair as alt
import pandas as pd
import streamlit as st

from problem2_student_analysis import config as students_config
from problem2_student_analysis.api_client import StudentAPIError, fetch_student_records
from problem2_student_analysis.data_processor import (
    StudentAnalysisResult,
    format_score,
    generate_score_chart,
    validate_and_process_records,
)
from problem2_student_analysis.main import running_mock_server

logger = logging.getLogger(__name__)


def build_interactive_score_chart(analysis: StudentAnalysisResult) -> alt.Chart:
    """Build an interactive Altair bar chart with a horizontal average reference line."""
    assert analysis.average_score is not None

    chart_rows = [
        {
            "Student ID": student.student_id,
            "Student Name": student.student_name,
            "Test Score": student.score,
            "Status": "Pass" if student.score >= students_config.PASSING_SCORE else "Fail",
            "Score Label": format_score(student.score),
        }
        for student in analysis.valid_students
    ]
    df = pd.DataFrame(chart_rows)

    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, size=48)
        .encode(
            x=alt.X("Student Name:N", sort=None, title="Student Names", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Test Score:Q", title="Test Scores", scale=alt.Scale(domain=[0, 110])),
            color=alt.Color(
                "Status:N",
                scale=alt.Scale(domain=["Pass", "Fail"], range=["#2E86AB", "#D9534F"]),
                legend=alt.Legend(title="Result"),
            ),
            tooltip=["Student ID:O", "Student Name:N", "Test Score:Q", "Status:N"],
        )
    )

    labels = (
        alt.Chart(df)
        .mark_text(dy=-10, fontWeight="bold", fontSize=12, color="#1A202C")
        .encode(
            x=alt.X("Student Name:N", sort=None),
            y=alt.Y("Test Score:Q"),
            text="Score Label:N",
        )
    )

    avg_df = pd.DataFrame(
        [
            {
                "Average Score": analysis.average_score,
                "Label": f"Average Score ({analysis.average_score:.2f})",
            }
        ]
    )

    avg_rule = (
        alt.Chart(avg_df)
        .mark_rule(color="#E67E22", strokeDash=[6, 4], strokeWidth=2.5)
        .encode(
            y="Average Score:Q",
            tooltip=[alt.Tooltip("Average Score:Q", format=".2f")],
        )
    )

    avg_text = (
        alt.Chart(avg_df)
        .mark_text(align="right", dx=-8, dy=-8, color="#C05621", fontWeight="bold", fontSize=12)
        .encode(
            x=alt.value("width"),
            y="Average Score:Q",
            text="Label:N",
        )
    )

    return (
        (bars + labels + avg_rule + avg_text)
        .properties(
            title="Student Test Score Analysis",
            height=400,
        )
        .configure_title(fontSize=16, anchor="start")
    )


def students_to_rows(analysis: StudentAnalysisResult) -> List[Dict[str, Any]]:
    """Format validated student records for tabular display."""
    return [
        {
            "Student ID": student.student_id,
            "Student Name": student.student_name,
            "Score": format_score(student.score),
            "Status": "Pass" if student.score >= students_config.PASSING_SCORE else "Fail",
        }
        for student in analysis.valid_students
    ]


def render_students_page() -> None:
    """Render the Student Performance Analysis Streamlit view."""
    st.subheader("Student Performance Analysis")
    st.caption(
        "Retrieves student scores via HTTP GET, validates numeric bounds (0–100), "
        "computes performance metrics, and generates interactive & downloadable charts."
    )

    if "student_analysis_result" not in st.session_state:
        st.session_state["student_analysis_result"] = None
    if "student_chart_bytes" not in st.session_state:
        st.session_state["student_chart_bytes"] = None

    with st.container(border=True):
        source_mode = st.radio(
            "API Source Mode",
            options=[
                "Local Flask Mock API (auto-start via HTTP GET)",
                "Running / Custom REST API URL",
            ],
            horizontal=True,
        )

        custom_url = students_config.API_URL
        if source_mode == "Running / Custom REST API URL":
            custom_url = st.text_input(
                "Student API Endpoint URL",
                value=students_config.API_URL,
                help="Ensure mock_api.py or an external student API is running at this URL.",
            )

        fetch_clicked = st.button("Fetch Student Data", type="primary")

    if fetch_clicked:
        use_auto_mock = source_mode == "Local Flask Mock API (auto-start via HTTP GET)"
        if not use_auto_mock and not custom_url.strip():
            st.error("Please enter a valid Student API URL.")
        else:
            try:
                with st.spinner("Requesting student scores from REST API and analyzing records..."):
                    if use_auto_mock:
                        with running_mock_server() as mock_url:
                            raw_records = fetch_student_records(api_url=mock_url)
                    else:
                        raw_records = fetch_student_records(api_url=custom_url.strip())

                    analysis = validate_and_process_records(raw_records)
                    chart_bytes: Optional[bytes] = None
                    if analysis.total_students > 0:
                        saved_chart: Path = generate_score_chart(
                            analysis, output_path=students_config.CHART_PATH
                        )
                        chart_bytes = saved_chart.read_bytes()

                st.session_state["student_analysis_result"] = analysis
                st.session_state["student_chart_bytes"] = chart_bytes

                if analysis.total_students == 0:
                    st.warning("API responded successfully, but no valid student records were found.")
                else:
                    st.success(f"Successfully retrieved and analyzed {analysis.total_students} student records.")
            except StudentAPIError as exc:
                logger.error("UI Student API error: %s", exc)
                st.error(f"API error: {exc}")
            except (ValueError, OSError, TypeError) as exc:
                logger.error("UI Student processing/chart error: %s", exc)
                st.error(f"Unable to process student data or generate chart: {exc}")
            except Exception as exc:
                logger.exception("Unexpected error in Student Performance UI: %s", exc)
                st.error("An unexpected error occurred while analyzing student performance.")

    analysis: Optional[StudentAnalysisResult] = st.session_state.get("student_analysis_result")
    chart_bytes: Optional[bytes] = st.session_state.get("student_chart_bytes")

    if analysis is None:
        st.info("Click **Fetch Student Data** to retrieve and analyze student scores from the REST API.")
        return

    col1, col2, col3, col4, col5, col6 = st.columns(6)
    col1.metric("Total Students", analysis.total_students)
    col2.metric(
        "Average Score",
        f"{analysis.average_score:.2f}" if analysis.average_score is not None else "N/A",
    )
    col3.metric(
        "Highest Score",
        format_score(analysis.highest_score) if analysis.highest_score is not None else "N/A",
    )
    col4.metric(
        "Lowest Score",
        format_score(analysis.lowest_score) if analysis.lowest_score is not None else "N/A",
    )
    col5.metric("Passed (>= 40)", analysis.passed_students)
    col6.metric("Failed (< 40)", analysis.failed_students)

    if analysis.invalid_records:
        with st.expander(f"Invalid / Skipped Student Records ({len(analysis.invalid_records)})", expanded=True):
            invalid_rows = [
                {"Record Index": item.index, "Reason": item.reason}
                for item in analysis.invalid_records
            ]
            st.dataframe(invalid_rows, use_container_width=True, hide_index=True)

    if analysis.total_students == 0:
        st.warning("No valid student records are available to display or chart.")
        return

    st.markdown("#### Interactive Score Visualization")
    st.altair_chart(build_interactive_score_chart(analysis), use_container_width=True)

    if chart_bytes is not None:
        dl_col, preview_col = st.columns([1.4, 3.6])
        with dl_col:
            st.download_button(
                label="Download Matplotlib Chart (PNG)",
                data=chart_bytes,
                file_name="student_scores.png",
                mime="image/png",
            )
        with preview_col:
            with st.expander("View Generated Matplotlib Chart (`output/student_scores.png`)"):
                st.image(chart_bytes, caption="Generated by problem2_student_analysis.data_processor")

    st.markdown("#### Student Records")
    st.dataframe(students_to_rows(analysis), use_container_width=True, hide_index=True)
