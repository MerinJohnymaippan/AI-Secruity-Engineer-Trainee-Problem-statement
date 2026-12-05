"""Validation, statistical analysis, and Matplotlib visualization for Problem 2."""

from dataclasses import dataclass
import logging
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    from . import config
except ImportError:
    import config

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StudentRecord:
    """Validated student score record."""

    student_id: int
    student_name: str
    score: float


@dataclass(frozen=True)
class InvalidStudentRecord:
    """Describes a skipped/invalid student record and why it was rejected."""

    index: int
    reason: str
    raw_record: Any


@dataclass(frozen=True)
class StudentAnalysisResult:
    """Complete result of validating and analyzing student score records."""

    valid_students: List[StudentRecord]
    invalid_records: List[InvalidStudentRecord]
    total_students: int
    average_score: Optional[float]
    highest_score: Optional[float]
    lowest_score: Optional[float]
    passed_students: int
    failed_students: int


def _validate_student_id(raw_id: Any) -> int:
    """Validate student_id as a positive integer (rejecting booleans)."""
    if isinstance(raw_id, bool):
        raise ValueError("student_id cannot be a boolean")
    if isinstance(raw_id, int):
        if raw_id <= 0:
            raise ValueError(f"student_id must be positive, got {raw_id}")
        return raw_id
    if isinstance(raw_id, str) and raw_id.strip().isdigit():
        parsed = int(raw_id.strip())
        if parsed <= 0:
            raise ValueError(f"student_id must be positive, got {parsed}")
        return parsed
    raise ValueError(f"invalid student_id: {raw_id!r}")


def _validate_student_name(raw_name: Any) -> str:
    """Validate student_name as a non-empty string."""
    if not isinstance(raw_name, str) or not raw_name.strip():
        raise ValueError("student_name must be a non-empty string")
    return raw_name.strip()


def _validate_score(raw_score: Any) -> float:
    """Validate score as a finite numeric value between 0 and 100 inclusive."""
    if isinstance(raw_score, bool) or not isinstance(raw_score, (int, float)):
        raise ValueError(f"score must be numeric, got {raw_score!r}")
    score = float(raw_score)
    if math.isnan(score) or math.isinf(score):
        raise ValueError("score cannot be NaN or infinite")
    if score < config.MIN_SCORE or score > config.MAX_SCORE:
        raise ValueError(
            f"score {score} out of allowed range [{config.MIN_SCORE}, {config.MAX_SCORE}]"
        )
    return score


def validate_and_process_records(
    raw_records: Sequence[Any],
    passing_score: float = config.PASSING_SCORE,
) -> StudentAnalysisResult:
    """Validate raw student records, compute statistics, and collect invalid entries."""
    if not isinstance(raw_records, Sequence) or isinstance(raw_records, (str, bytes)):
        raise TypeError("raw_records must be a sequence of student records")

    valid_students: List[StudentRecord] = []
    invalid_records: List[InvalidStudentRecord] = []
    seen_ids = set()

    for index, record in enumerate(raw_records):
        if not isinstance(record, dict):
            reason = f"expected dict, got {type(record).__name__}"
            logger.warning("Invalid student record at index %d: %s", index, reason)
            invalid_records.append(InvalidStudentRecord(index=index, reason=reason, raw_record=record))
            continue

        try:
            student_id = _validate_student_id(record.get("student_id"))
            if student_id in seen_ids:
                raise ValueError(f"duplicate student_id {student_id}")
            student_name = _validate_student_name(record.get("student_name"))
            score = _validate_score(record.get("score"))
        except ValueError as exc:
            reason = str(exc)
            logger.warning("Skipping invalid student record at index %d: %s", index, reason)
            invalid_records.append(InvalidStudentRecord(index=index, reason=reason, raw_record=record))
            continue

        seen_ids.add(student_id)
        valid_students.append(
            StudentRecord(student_id=student_id, student_name=student_name, score=score)
        )

    total_students = len(valid_students)
    if total_students == 0:
        logger.warning("No valid student records available for statistical analysis")
        return StudentAnalysisResult(
            valid_students=[],
            invalid_records=invalid_records,
            total_students=0,
            average_score=None,
            highest_score=None,
            lowest_score=None,
            passed_students=0,
            failed_students=0,
        )

    scores = [student.score for student in valid_students]
    average_score = sum(scores) / total_students
    highest_score = max(scores)
    lowest_score = min(scores)
    passed_students = sum(1 for s in scores if s >= passing_score)
    failed_students = total_students - passed_students

    logger.info(
        "Analyzed %d valid students (invalid=%d, avg=%.2f, max=%.2f, min=%.2f)",
        total_students,
        len(invalid_records),
        average_score,
        highest_score,
        lowest_score,
    )

    return StudentAnalysisResult(
        valid_students=valid_students,
        invalid_records=invalid_records,
        total_students=total_students,
        average_score=average_score,
        highest_score=highest_score,
        lowest_score=lowest_score,
        passed_students=passed_students,
        failed_students=failed_students,
    )


def format_score(value: float) -> str:
    """Format numeric score cleanly without trailing .0 for whole integers."""
    return str(int(value)) if value.is_integer() else f"{value:.2f}"


def generate_score_chart(
    analysis: StudentAnalysisResult,
    output_path: Union[str, Path] = config.CHART_PATH,
) -> Path:
    """Generate and save a Matplotlib bar chart of individual student scores.

    Raises:
        ValueError: If there are no valid students to plot.
        OSError: If writing the chart image fails.
    """
    if not analysis.valid_students or analysis.average_score is None:
        raise ValueError("Cannot generate chart: no valid student records available.")

    destination = Path(output_path)
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        logger.error("Failed to create output directory %s: %s", destination.parent, exc)
        raise

    names = [student.student_name for student in analysis.valid_students]
    scores = [student.score for student in analysis.valid_students]
    avg = analysis.average_score

    fig, ax = plt.subplots(figsize=(10, 6))
    try:
        colors = [
            "#2E86AB" if score >= config.PASSING_SCORE else "#D9534F"
            for score in scores
        ]
        bars = ax.bar(names, scores, color=colors, edgecolor="#1B3B48", width=0.55, zorder=3)

        ax.axhline(
            y=avg,
            color="#E67E22",
            linestyle="--",
            linewidth=2,
            label=f"Average Score ({avg:.2f})",
            zorder=4,
        )

        for bar, score in zip(bars, scores):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 1.5,
                format_score(score),
                ha="center",
                va="bottom",
                fontsize=10,
                fontweight="bold",
                zorder=5,
                bbox={"boxstyle": "round,pad=0.15", "facecolor": "white", "edgecolor": "none", "alpha": 0.8},
            )

        ax.set_title("Student Test Score Analysis", fontsize=14, fontweight="bold", pad=14)
        ax.set_xlabel("Student Names", fontsize=11, labelpad=8)
        ax.set_ylabel("Test Scores", fontsize=11, labelpad=8)
        ax.set_ylim(0, 110)
        ax.grid(axis="y", linestyle="--", alpha=0.5, zorder=0)
        ax.legend(loc="upper right")

        if len(names) > 6:
            plt.setp(ax.get_xticklabels(), rotation=25, ha="right")

        fig.tight_layout()
        fig.savefig(destination, dpi=150)
        logger.info("Saved student score chart to %s", destination)
    except OSError as exc:
        logger.error("Failed to write chart to %s: %s", destination, exc)
        raise
    finally:
        plt.close(fig)

    return destination
