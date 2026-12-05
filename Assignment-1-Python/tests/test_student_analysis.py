"""Automated tests for Problem 2: Student data processing and visualization."""

from unittest.mock import Mock, patch

import pytest
import requests

from problem2_student_analysis import api_client, data_processor
from problem2_student_analysis.mock_api import create_app


def test_fetch_student_records_success():
    sample = [
        {"student_id": 101, "student_name": "John", "score": 80},
        {"student_id": 102, "student_name": "David", "score": 90},
    ]
    mock_resp = Mock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = sample

    with patch("problem2_student_analysis.api_client.requests.get", return_value=mock_resp):
        records = api_client.fetch_student_records("http://127.0.0.1:5000/api/students")

    assert records == sample


def test_fetch_student_records_connection_error():
    with patch(
        "problem2_student_analysis.api_client.requests.get",
        side_effect=requests.exceptions.ConnectionError("Connection refused"),
    ):
        with pytest.raises(api_client.StudentAPIError, match="Unable to connect"):
            api_client.fetch_student_records("http://127.0.0.1:5000/api/students")


def test_mock_flask_api_endpoint():
    app = create_app()
    client = app.test_client()
    response = client.get("/api/students")
    assert response.status_code == 200
    payload = response.get_json()
    assert isinstance(payload, list)
    assert len(payload) == 5
    assert payload[0]["student_name"] == "John"


def test_average_highest_lowest_and_pass_fail():
    raw_records = [
        {"student_id": 101, "student_name": "John", "score": 80},
        {"student_id": 102, "student_name": "David", "score": 90},
        {"student_id": 103, "student_name": "Sarah", "score": 70},
        {"student_id": 104, "student_name": "Alex", "score": 35},
        {"student_id": 105, "student_name": "Mary", "score": 95},
    ]
    result = data_processor.validate_and_process_records(raw_records)

    assert result.total_students == 5
    assert result.average_score == pytest.approx(74.0)
    assert result.highest_score == pytest.approx(95.0)
    assert result.lowest_score == pytest.approx(35.0)
    assert result.passed_students == 4
    assert result.failed_students == 1
    assert result.invalid_records == []


def test_invalid_score_and_record_handling():
    raw_records = [
        {"student_id": 101, "student_name": "John", "score": 85},
        {"student_id": 102, "student_name": "Negative", "score": -5},
        {"student_id": 103, "student_name": "TooHigh", "score": 105},
        {"student_id": 104, "student_name": "NonNumeric", "score": "eighty"},
        {"student_id": 105, "student_name": "BoolScore", "score": True},
        {"student_id": 106, "student_name": "", "score": 75},
        {"student_id": None, "student_name": "NoID", "score": 75},
        "malformed-entry",
    ]
    result = data_processor.validate_and_process_records(raw_records)

    assert result.total_students == 1
    assert result.average_score == pytest.approx(85.0)
    assert len(result.invalid_records) == 7


def test_duplicate_student_id_handling():
    raw_records = [
        {"student_id": 101, "student_name": "John", "score": 80},
        {"student_id": 101, "student_name": "John Duplicate", "score": 99},
        {"student_id": 102, "student_name": "Mary", "score": 90},
    ]
    result = data_processor.validate_and_process_records(raw_records)

    assert result.total_students == 2
    assert [s.student_name for s in result.valid_students] == ["John", "Mary"]
    assert result.average_score == pytest.approx(85.0)
    assert len(result.invalid_records) == 1
    assert "duplicate student_id" in result.invalid_records[0].reason


def test_empty_dataset_handling():
    result = data_processor.validate_and_process_records([])

    assert result.total_students == 0
    assert result.average_score is None
    assert result.highest_score is None
    assert result.lowest_score is None
    assert result.passed_students == 0
    assert result.failed_students == 0


def test_chart_generation(tmp_path):
    raw_records = [
        {"student_id": 101, "student_name": "John", "score": 80},
        {"student_id": 102, "student_name": "David", "score": 90},
        {"student_id": 103, "student_name": "Sarah", "score": 70},
    ]
    analysis = data_processor.validate_and_process_records(raw_records)
    chart_file = tmp_path / "output" / "student_scores.png"

    saved_path = data_processor.generate_score_chart(analysis, output_path=chart_file)

    assert saved_path.exists()
    assert saved_path.stat().st_size > 0

    empty_analysis = data_processor.validate_and_process_records([])
    with pytest.raises(ValueError, match="no valid student records"):
        data_processor.generate_score_chart(empty_analysis, output_path=chart_file)
