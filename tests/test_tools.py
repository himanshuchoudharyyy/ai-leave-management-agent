import json
import shutil
from datetime import date, timedelta
from pathlib import Path

import pytest

import tools


@pytest.fixture
def test_data(tmp_path, monkeypatch):
    """Use isolated copies of project data for every test."""

    project_data = Path(__file__).resolve().parents[1] / "data"

    for filename in [
        "employees.json",
        "leave_balances.json",
        "holidays.json",
        "leave_policy.json",
        "managers.json",
    ]:
        shutil.copy(project_data / filename, tmp_path / filename)

    # Start every test with no existing applications.
    (tmp_path / "leave_applications.json").write_text(
        "[]", encoding="utf-8"
    )

    monkeypatch.setattr(tools, "DATA_DIR", tmp_path)

    return tmp_path


def future_working_range(days):
    """Find a future date range containing the requested working days."""

    holidays = {
        item["date"]
        for item in tools.load_json("holidays.json")
    }

    start = date.today() + timedelta(days=10)

    while start.weekday() >= 5 or str(start) in holidays:
        start += timedelta(days=1)

    current = start
    working_count = 0

    while working_count < days:
        if current.weekday() < 5 and str(current) not in holidays:
            working_count += 1

        current += timedelta(days=1)

    end = current - timedelta(days=1)

    return str(start), str(end)


def test_check_valid_employee_balance(test_data):
    result = tools.check_leave_balance(
        "EMP001", "casual_leave"
    )

    assert result["success"] is True
    assert result["employee"] == "Rahul Sharma"
    assert result["balance"]["available"] == 8


def test_invalid_employee_balance(test_data):
    result = tools.check_leave_balance("EMP999")

    assert result["success"] is False
    assert "Employee not found" in result["message"]


def test_invalid_leave_type(test_data):
    result = tools.check_leave_balance(
        "EMP001", "unpaid_leave"
    )

    assert result["success"] is False
    assert result["message"] == "Invalid leave type."


def test_get_leave_policy(test_data):
    result = tools.get_leave_policy("casual_leave")

    assert result["success"] is True
    assert result["leave_type"]["annual_entitlement"] == 12
    assert result["leave_type"]["max_consecutive_days"] == 3


def test_check_company_holiday(test_data):
    result = tools.check_holidays(
        "2026-12-01", "2026-12-31"
    )

    assert result["success"] is True
    assert result["holiday_count"] == 1
    assert result["holidays"][0]["name"] == "Christmas"


def test_calculate_working_days(test_data):
    result = tools.calculate_leave_days(
        "2026-12-24", "2026-12-28"
    )

    assert result["success"] is True
    assert result["working_days"] == 2
    assert result["working_dates"] == [
        "2026-12-24",
        "2026-12-28",
    ]


def test_invalid_date_range(test_data):
    result = tools.calculate_leave_days(
        "2026-12-20", "2026-12-15"
    )

    assert result["success"] is False


def test_past_leave_dates(test_data):
    yesterday = date.today() - timedelta(days=1)

    result = tools.prepare_leave_request(
        "EMP001",
        "casual_leave",
        str(yesterday),
        str(yesterday),
    )

    assert result["success"] is False
    assert "Past leave dates" in result["message"]


def test_insufficient_leave_balance(test_data):
    start, end = future_working_range(3)

    result = tools.prepare_leave_request(
        "EMP003",
        "casual_leave",
        start,
        end,
    )

    assert result["success"] is False
    assert result["available_days"] == 2
    assert result["requested_days"] == 3


def test_duplicate_leave_request(test_data):
    start, end = future_working_range(2)

    first = tools.prepare_leave_request(
        "EMP001", "casual_leave", start, end
    )

    second = tools.prepare_leave_request(
        "EMP001", "casual_leave", start, end
    )

    assert first["success"] is True
    assert second["success"] is False
    assert "overlapping" in second["message"]


def test_employee_confirmation_submits_request(test_data):
    start, end = future_working_range(2)

    prepared = tools.prepare_leave_request(
        "EMP001", "casual_leave", start, end
    )

    application_id = prepared["application"]["application_id"]

    result = tools.confirm_leave_request(
        "EMP001", application_id, True
    )

    assert result["success"] is True
    assert result["application"]["status"] == "pending_approval"
    assert result["application"]["employee_confirmed"] is True


def test_employee_cancellation(test_data):
    start, end = future_working_range(1)

    prepared = tools.prepare_leave_request(
        "EMP001", "casual_leave", start, end
    )

    application_id = prepared["application"]["application_id"]

    result = tools.confirm_leave_request(
        "EMP001", application_id, False
    )

    assert result["success"] is True
    assert result["message"] == "Leave request cancelled."


def test_unauthorized_employee_confirmation(test_data):
    start, end = future_working_range(1)

    prepared = tools.prepare_leave_request(
        "EMP001", "casual_leave", start, end
    )

    application_id = prepared["application"]["application_id"]

    result = tools.confirm_leave_request(
        "EMP002", application_id, True
    )

    assert result["success"] is False
    assert "not authorized" in result["message"]


def test_balance_not_deducted_before_manager_approval(test_data):
    start, end = future_working_range(2)

    before = tools.check_leave_balance(
        "EMP001", "casual_leave"
    )

    prepared = tools.prepare_leave_request(
        "EMP001", "casual_leave", start, end
    )

    application_id = prepared["application"]["application_id"]

    tools.confirm_leave_request(
        "EMP001", application_id, True
    )

    after = tools.check_leave_balance(
        "EMP001", "casual_leave"
    )

    assert before["balance"]["available"] == 8
    assert after["balance"]["available"] == 8

def test_confirmation_rechecks_overlapping_requests(test_data):
    start, end = future_working_range(2)

    prepared = tools.prepare_leave_request(
        "EMP001", "casual_leave", start, end
    )

    application_id = prepared["application"]["application_id"]

    # Simulate another overlapping application appearing
    # after the original request was prepared.
    applications = tools.load_json("leave_applications.json")

    applications.append({
        "application_id": "LV-9999",
        "employee_id": "EMP001",
        "leave_type": "casual_leave",
        "start_date": start,
        "end_date": end,
        "total_days": 2,
        "status": "pending_approval",
        "employee_confirmed": True
    })

    tools.save_json("leave_applications.json", applications)

    result = tools.confirm_leave_request(
        "EMP001", application_id, True
    )

    assert result["success"] is False
    assert "overlapping" in result["message"].lower()

# ==========================================
# MANAGER APPROVAL TESTS
# ==========================================

def create_pending_application():
    """Create a sample employee-confirmed pending application."""

    start_date, end_date = future_working_range(2)

    application = {
        "application_id": "LV-TEST-001",
        "employee_id": "EMP001",
        "employee_name": "Rahul Sharma",
        "leave_type": "casual_leave",
        "start_date": start_date,
        "end_date": end_date,
        "total_days": 2,
        "status": "pending_approval",
        "employee_confirmed": True
    }

    tools.save_json("leave_applications.json", [application])

    return application


def test_active_manager_can_view_pending_applications(test_data):
    create_pending_application()

    result = tools.get_pending_leave_applications("MGR001")

    assert result["success"] is True
    assert result["total_pending"] == 1
    assert result["manager"] == "Demo Manager"


def test_invalid_manager_cannot_view_applications(test_data):
    result = tools.get_pending_leave_applications("MGR999")

    assert result["success"] is False
    assert "Manager not found" in result["message"]


def test_manager_approval_deducts_leave_balance(test_data):
    application = create_pending_application()

    result = tools.approve_leave_application(
        "MGR001",
        application["application_id"]
    )

    balance = tools.check_leave_balance(
        "EMP001",
        "casual_leave"
    )

    assert result["success"] is True
    assert result["application"]["status"] == "approved"
    assert balance["balance"]["used"] == 6
    assert balance["balance"]["available"] == 6


def test_manager_rejection_does_not_deduct_balance(test_data):
    application = create_pending_application()

    result = tools.reject_leave_application(
        "MGR001",
        application["application_id"],
        "Insufficient project coverage."
    )

    balance = tools.check_leave_balance(
        "EMP001",
        "casual_leave"
    )

    assert result["success"] is True
    assert result["application"]["status"] == "rejected"
    assert result["application"]["rejection_reason"] == (
        "Insufficient project coverage."
    )
    assert balance["balance"]["used"] == 4
    assert balance["balance"]["available"] == 8


def test_duplicate_approval_does_not_deduct_balance_twice(test_data):
    application = create_pending_application()

    first_result = tools.approve_leave_application(
        "MGR001",
        application["application_id"]
    )

    second_result = tools.approve_leave_application(
        "MGR001",
        application["application_id"]
    )

    balance = tools.check_leave_balance(
        "EMP001",
        "casual_leave"
    )

    assert first_result["success"] is True
    assert second_result["success"] is False
    assert "no longer pending" in second_result["message"]
    assert balance["balance"]["used"] == 6
    assert balance["balance"]["available"] == 6


def test_insufficient_balance_prevents_manager_approval(test_data):
    application = create_pending_application()

    balances = tools.load_json("leave_balances.json")

    balances[0]["leave_types"]["casual_leave"]["used"] = 11
    balances[0]["leave_types"]["casual_leave"]["available"] = 1

    tools.save_json("leave_balances.json", balances)

    result = tools.approve_leave_application(
        "MGR001",
        application["application_id"]
    )

    assert result["success"] is False
    assert "Insufficient leave balance" in result["message"]

    applications = tools.load_json("leave_applications.json")

    assert applications[0]["status"] == "pending_approval"


def test_unauthorized_manager_cannot_approve_leave(test_data):
    application = create_pending_application()

    result = tools.approve_leave_application(
        "MGR999",
        application["application_id"]
    )

    assert result["success"] is False
    assert "Manager not found" in result["message"]

    balance = tools.check_leave_balance(
        "EMP001",
        "casual_leave"
    )

    assert balance["balance"]["available"] == 8