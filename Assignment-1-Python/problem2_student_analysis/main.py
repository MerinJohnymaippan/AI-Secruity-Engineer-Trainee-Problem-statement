"""Entry point for Problem 2: Fetch student scores, analyze, and generate bar chart."""

import argparse
from contextlib import contextmanager
import logging
from pathlib import Path
import sys
import threading
from typing import Iterator, Optional, Sequence
from werkzeug.serving import make_server

try:
    from . import config
    from .api_client import StudentAPIError, fetch_student_records
    from .data_processor import (
        StudentAnalysisResult,
        format_score,
        generate_score_chart,
        validate_and_process_records,
    )
    from .mock_api import create_app
except ImportError:
    import config
    from api_client import StudentAPIError, fetch_student_records
    from data_processor import (
        StudentAnalysisResult,
        format_score,
        generate_score_chart,
        validate_and_process_records,
    )
    from mock_api import create_app


def configure_logging() -> None:
    """Configure application logging."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )


@contextmanager
def running_mock_server(host: str = config.MOCK_API_HOST, port: int = 0) -> Iterator[str]:
    """Run the local Flask mock API in a background thread for self-contained execution."""
    app = create_app()
    server = make_server(host, port, app)
    assigned_port = server.server_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://{host}:{assigned_port}/api/students"
    finally:
        server.shutdown()
        thread.join(timeout=5)


def format_analysis_summary(analysis: StudentAnalysisResult) -> str:
    """Format the student performance analysis summary for terminal output."""
    lines = ["STUDENT PERFORMANCE ANALYSIS"]
    lines.append(f"Total students: {analysis.total_students}")

    if analysis.total_students == 0:
        lines.append("Average score: N/A")
        lines.append("Highest score: N/A")
        lines.append("Lowest score: N/A")
    else:
        assert analysis.average_score is not None
        assert analysis.highest_score is not None
        assert analysis.lowest_score is not None
        lines.append(f"Average score: {analysis.average_score:.2f}")
        lines.append(f"Highest score: {format_score(analysis.highest_score)}")
        lines.append(f"Lowest score: {format_score(analysis.lowest_score)}")

    lines.append(f"Passed students: {analysis.passed_students}")
    lines.append(f"Failed students: {analysis.failed_students}")

    if analysis.invalid_records:
        lines.append("")
        lines.append(f"Invalid/skipped records ({len(analysis.invalid_records)}):")
        for item in analysis.invalid_records:
            lines.append(f"  - Record #{item.index}: {item.reason}")

    return "\n".join(lines)


def run(
    api_url: str,
    output_path: Path,
    with_mock_server: bool = False,
) -> int:
    """Execute the Problem 2 workflow and return an exit status code."""
    try:
        if with_mock_server:
            with running_mock_server() as mock_url:
                raw_records = fetch_student_records(api_url=mock_url)
        else:
            raw_records = fetch_student_records(api_url=api_url)
    except StudentAPIError as exc:
        print(f"Error fetching student records: {exc}", file=sys.stderr)
        return 1

    analysis = validate_and_process_records(raw_records)
    print()
    print(format_analysis_summary(analysis))

    if analysis.total_students == 0:
        print("\nChart was not generated because there are no valid student records.")
        return 0

    try:
        saved_path = generate_score_chart(analysis, output_path=output_path)
    except (ValueError, OSError) as exc:
        print(f"Error generating score chart: {exc}", file=sys.stderr)
        return 1

    print(f"\nChart saved to: {saved_path}")
    return 0


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Analyze student scores from a REST API and generate a bar chart."
    )
    parser.add_argument(
        "--api-url",
        default=config.API_URL,
        help=f"Student API URL (default: {config.API_URL})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=config.CHART_PATH,
        help=f"Output path for chart PNG (default: {config.CHART_PATH})",
    )
    parser.add_argument(
        "--with-mock-server",
        action="store_true",
        help="Start the local Flask mock API automatically for this run.",
    )
    return parser.parse_args(argv)


def main() -> int:
    """Application main entry point."""
    configure_logging()
    args = parse_args()
    return run(
        api_url=args.api_url,
        output_path=args.output,
        with_mock_server=args.with_mock_server,
    )


if __name__ == "__main__":
    sys.exit(main())
