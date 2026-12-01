import json
from pathlib import Path
from datetime import datetime, timedelta
from uuid import uuid4


# ==========================================
# CONFIGURATION
# ==========================================

DATA_DIR = Path(__file__).resolve().parent / "data"


# ==========================================
# DATA MANAGEMENT
# ==========================================

def load_json(filename):
    """Load JSON data."""

    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {filename}")

    with open(file_path, "r", encoding="utf-8-sig") as file:
        return json.load(file)


def save_json(filename, data):
    """Save JSON data safely using a temporary file."""

    file_path = DATA_DIR / filename
    temp_path = file_path.with_suffix(".tmp")

    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    temp_path.replace(file_path)


def get_employee(employee_id):
    """Retrieve an active employee."""

    employees = load_json("employees.json")

    for employee in employees:

        if employee["employee_id"] == employee_id:

            if employee["status"] == "active":
                return employee

            return None

    return None


def parse_date(date_value):
    """Validate and parse YYYY-MM-DD dates."""

    try:
        return datetime.strptime(
            date_value, "%Y-%m-%d"
        ).date()

    except (ValueError, TypeError):
        return None


def get_next_application_id(applications):
    """Generate the next unique application ID."""

    existing_numbers = []

    for application in applications:

        application_id = application.get("application_id", "")

        if application_id.startswith("LV-"):

            try:
                existing_numbers.append(
                    int(application_id.split("-")[1])
                )

            except ValueError:
                continue

    next_number = max(existing_numbers, default=1000) + 1

    return f"LV-{next_number}"


# ==========================================
# TOOL 1: CHECK LEAVE BALANCE
# ==========================================

def check_leave_balance(employee_id, leave_type=None):
    """Check employee leave balance."""

    employee = get_employee(employee_id)

    if not employee:
        return {
            "success": False,
            "message": "Employee not found or inactive."
        }

    balances = load_json("leave_balances.json")

    for record in balances:

        if record["employee_id"] == employee_id:

            leave_types = record["leave_types"]

            if leave_type:

                leave_type = leave_type.lower()

                if leave_type not in leave_types:
                    return {
                        "success": False,
                        "message": "Invalid leave type."
                    }

                return {
                    "success": True,
                    "employee": employee["name"],
                    "leave_type": leave_type,
                    "balance": leave_types[leave_type]
                }

            return {
                "success": True,
                "employee": employee["name"],
                "leave_balances": leave_types
            }

    return {
        "success": False,
        "message": "Leave balance record not found."
    }


# ==========================================
# TOOL 2: CHECK HOLIDAYS
# ==========================================

def check_holidays(start_date, end_date):
    """Check company holidays within a date range."""

    start = parse_date(start_date)
    end = parse_date(end_date)

    if not start or not end:
        return {
            "success": False,
            "message": "Invalid date format. Use YYYY-MM-DD."
        }

    if start > end:
        return {
            "success": False,
            "message": "Start date cannot be after end date."
        }

    holidays = load_json("holidays.json")

    matching_holidays = []

    for holiday in holidays:

        holiday_date = parse_date(holiday["date"])

        if holiday_date and start <= holiday_date <= end:
            matching_holidays.append(holiday)

    return {
        "success": True,
        "start_date": start_date,
        "end_date": end_date,
        "holidays": matching_holidays,
        "holiday_count": len(matching_holidays)
    }


# ==========================================
# TOOL 3: GET LEAVE POLICY
# ==========================================

def get_leave_policy(leave_type=None):
    """Retrieve company leave policy."""

    policy = load_json("leave_policy.json")

    if leave_type:

        leave_type = leave_type.lower()

        if leave_type not in policy["leave_types"]:
            return {
                "success": False,
                "message": "Invalid leave type."
            }

        return {
            "success": True,
            "policy_name": policy["policy_name"],
            "leave_type": policy["leave_types"][leave_type],
            "general_rules": policy["general_rules"]
        }

    return {
        "success": True,
        "policy": policy
    }


# ==========================================
# TOOL 4: CALCULATE LEAVE DAYS
# ==========================================

def calculate_leave_days(start_date, end_date):
    """Calculate working days using company policy."""

    start = parse_date(start_date)
    end = parse_date(end_date)

    if not start or not end:
        return {
            "success": False,
            "message": "Invalid date format. Use YYYY-MM-DD."
        }

    if start > end:
        return {
            "success": False,
            "message": "Start date cannot be after end date."
        }

    policy = load_json("leave_policy.json")

    working_weekdays = {
        day.lower()
        for day in policy["working_days"]
    }

    weekday_names = [
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday"
    ]

    holidays = load_json("holidays.json")

    holiday_dates = {
        parse_date(holiday["date"])
        for holiday in holidays
    }

    working_dates = []
    excluded_days = []

    current_date = start

    while current_date <= end:

        weekday = weekday_names[current_date.weekday()]

        if weekday not in working_weekdays:

            excluded_days.append({
                "date": str(current_date),
                "reason": "Non-working day"
            })

        elif current_date in holiday_dates:

            excluded_days.append({
                "date": str(current_date),
                "reason": "Company Holiday"
            })

        else:

            working_dates.append(str(current_date))

        current_date += timedelta(days=1)

    return {
        "success": True,
        "start_date": start_date,
        "end_date": end_date,
        "total_calendar_days": (end - start).days + 1,
        "working_days": len(working_dates),
        "working_dates": working_dates,
        "excluded_days": excluded_days
    }


# ==========================================
# TOOL 5: PREPARE LEAVE REQUEST
# ==========================================

def prepare_leave_request(
    employee_id,
    leave_type,
    start_date,
    end_date
):
    """
    Validate and prepare a leave request.

    This function does not submit the application.
    Employee confirmation is required separately.
    """

    employee = get_employee(employee_id)

    if not employee:
        return {
            "success": False,
            "message": "Employee not found or inactive."
        }

    leave_type = leave_type.lower()

    policy = get_leave_policy(leave_type)

    if not policy["success"]:
        return policy

    start = parse_date(start_date)
    end = parse_date(end_date)

    if not start or not end:
        return {
            "success": False,
            "message": "Invalid date format. Use YYYY-MM-DD."
        }

    today = datetime.now().date()

    if start < today or end < today:
        return {
            "success": False,
            "message": "Past leave dates are not allowed."
        }

    calculation = calculate_leave_days(
        start_date,
        end_date
    )

    if not calculation["success"]:
        return calculation

    requested_days = calculation["working_days"]

    if requested_days == 0:
        return {
            "success": False,
            "message": "No working days in requested period."
        }

    leave_rules = policy["leave_type"]

    if requested_days > leave_rules["max_consecutive_days"]:
        return {
            "success": False,
            "message": "Maximum consecutive leave limit exceeded."
        }

    balance = check_leave_balance(
        employee_id,
        leave_type
    )

    if not balance["success"]:
        return balance

    available_days = balance["balance"]["available"]

    if requested_days > available_days:
        return {
            "success": False,
            "message": "Insufficient leave balance.",
            "available_days": available_days,
            "requested_days": requested_days
        }

    notice_days = (start - today).days

    required_notice = leave_rules["advance_notice_days"]

    if notice_days < required_notice:
        return {
            "success": False,
            "message": "Insufficient advance notice.",
            "required_notice_days": required_notice
        }

    applications = load_json("leave_applications.json")

    # Check overlapping active applications.

    for existing in applications:

        if existing["employee_id"] != employee_id:
            continue

        if existing["status"] in ["cancelled", "rejected"]:
            continue

        existing_start = parse_date(existing["start_date"])
        existing_end = parse_date(existing["end_date"])

        if existing_start and existing_end:

            if start <= existing_end and end >= existing_start:
                return {
                    "success": False,
                    "message": "An overlapping leave request already exists."
                }

    # Create a pending confirmation request.

    application_id = get_next_application_id(applications)

    application = {
        "application_id": application_id,
        "employee_id": employee_id,
        "employee_name": employee["name"],
        "leave_type": leave_type,
        "start_date": start_date,
        "end_date": end_date,
        "total_days": requested_days,
        "status": "awaiting_employee_confirmation",
        "employee_confirmed": False,
        "created_at": datetime.now().isoformat()
    }

    applications.append(application)

    save_json("leave_applications.json", applications)

    return {
        "success": True,
        "message": "Leave request prepared. Employee confirmation required.",
        "application": application,
        "remaining_balance_if_submitted": available_days - requested_days
    }


# ==========================================
# PYTHON-CONTROLLED CONFIRMATION
# NOT EXPOSED TO GEMINI
# ==========================================

def confirm_leave_request(
    employee_id,
    application_id,
    employee_confirmed
):
    """
    Confirm or cancel a prepared leave request.

    This function must only be called by the Python
    agent controller after receiving employee input.
    """

    applications = load_json("leave_applications.json")

    application = None

    for record in applications:

        if record["application_id"] == application_id:
            application = record
            break

    if not application:
        return {
            "success": False,
            "message": "Leave request not found."
        }

    if application["employee_id"] != employee_id:
        return {
            "success": False,
            "message": "Employee is not authorized for this request."
        }

    if application["status"] != "awaiting_employee_confirmation":
        return {
            "success": False,
            "message": "Request is no longer awaiting confirmation."
        }

    if employee_confirmed is not True:

        application["status"] = "cancelled"
        application["employee_confirmed"] = False

        save_json("leave_applications.json", applications)

        return {
            "success": True,
            "message": "Leave request cancelled."
        }

    # Revalidate the balance and date overlap immediately
    # before submitting the application.

    balance = check_leave_balance(
        employee_id,
        application["leave_type"]
    )

    if not balance["success"]:
        return balance

    if application["total_days"] > balance["balance"]["available"]:
        return {
            "success": False,
            "message": "Insufficient balance at confirmation time."
        }

        # Recheck overlapping applications before submission.
    for existing in applications:

        # Ignore the application currently being confirmed.
        if existing["application_id"] == application_id:
            continue

        if existing["employee_id"] != employee_id:
            continue

        if existing["status"] in ["cancelled", "rejected"]:
            continue

        existing_start = parse_date(existing["start_date"])
        existing_end = parse_date(existing["end_date"])

        if existing_start and existing_end:

            if (
                parse_date(application["start_date"]) <= existing_end
                and parse_date(application["end_date"]) >= existing_start
            ):
                return {
                    "success": False,
                    "message": "An overlapping leave request already exists."
                }

    application["status"] = "pending_approval"
    application["employee_confirmed"] = True
    application["confirmed_at"] = datetime.now().isoformat()

    save_json("leave_applications.json", applications)

    return {
        "success": True,
        "message": "Leave application submitted successfully.",
        "application": application
    }

# ==========================================
# MANAGER APPROVAL WORKFLOW
# ==========================================

def get_manager(manager_id):
    """Retrieve an active and authorized manager."""

    managers = load_json("managers.json")

    for manager in managers:

        if manager["manager_id"] == manager_id:

            if (
                manager["status"] == "active"
                and manager["role"] == "manager"
            ):
                return manager

            return None

    return None


def get_pending_leave_applications(manager_id):
    """Retrieve pending leave applications for an authorized manager."""

    manager = get_manager(manager_id)

    if not manager:
        return {
            "success": False,
            "message": "Manager not found or inactive."
        }

    applications = load_json("leave_applications.json")

    pending_applications = [
        application
        for application in applications
        if (
            application["status"] == "pending_approval"
            and application.get("employee_confirmed") is True
        )
    ]

    return {
        "success": True,
        "manager": manager["name"],
        "total_pending": len(pending_applications),
        "applications": pending_applications
    }


def _review_leave_application(
    manager_id,
    application_id,
    decision,
    rejection_reason=None
):
    """Internal function to approve or reject a leave application."""

    manager = get_manager(manager_id)

    if not manager:
        return {
            "success": False,
            "message": "Manager not found or inactive."
        }

    applications = load_json("leave_applications.json")

    application = next(
        (
            item for item in applications
            if item["application_id"] == application_id
        ),
        None
    )

    if not application:
        return {
            "success": False,
            "message": "Leave application not found."
        }

    if application["status"] != "pending_approval":
        return {
            "success": False,
            "message": "Application is no longer pending approval."
        }

    if application.get("employee_confirmed") is not True:
        return {
            "success": False,
            "message": "Employee confirmation is required."
        }

    employee_id = application["employee_id"]

    employee = get_employee(employee_id)

    if not employee:
        return {
            "success": False,
            "message": "Employee not found or inactive."
        }

    if decision == "approve":

        leave_type = application["leave_type"]
        total_days = application["total_days"]

        if (
            not isinstance(total_days, int)
            or isinstance(total_days, bool)
            or total_days <= 0
        ):
            return {
                "success": False,
                "message": "Invalid leave duration."
            }

        start_date = parse_date(application["start_date"])
        end_date = parse_date(application["end_date"])

        if not start_date or not end_date or start_date > end_date:
            return {
                "success": False,
                "message": "Invalid application dates."
            }

        # Prevent overlap with an already approved application.
        for existing in applications:

            if existing["application_id"] == application_id:
                continue

            if existing["employee_id"] != employee_id:
                continue

            if existing["status"] != "approved":
                continue

            existing_start = parse_date(existing["start_date"])
            existing_end = parse_date(existing["end_date"])

            if (
                existing_start
                and existing_end
                and start_date <= existing_end
                and end_date >= existing_start
            ):
                return {
                    "success": False,
                    "message": (
                        "These dates overlap an already approved "
                        "leave application."
                    )
                }

        balances = load_json("leave_balances.json")

        balance_record = next(
            (
                record for record in balances
                if record["employee_id"] == employee_id
            ),
            None
        )

        if not balance_record:
            return {
                "success": False,
                "message": "Employee leave balance record not found."
            }

        leave_balance = balance_record["leave_types"].get(leave_type)

        if not leave_balance:
            return {
                "success": False,
                "message": "Invalid leave type in application."
            }

        if leave_balance["available"] < total_days:
            return {
                "success": False,
                "message": "Insufficient leave balance for approval."
            }

        # Update balance only after all approval checks pass.
        original_balances = json.loads(json.dumps(balances))

        leave_balance["used"] += total_days
        leave_balance["available"] -= total_days

        application["status"] = "approved"
        application["manager_id"] = manager_id
        application["manager_name"] = manager["name"]
        application["reviewed_at"] = datetime.now().isoformat()

        try:
            save_json("leave_balances.json", balances)
            save_json("leave_applications.json", applications)

        except Exception:
            # Attempt to restore the original balance if saving fails.
            save_json("leave_balances.json", original_balances)
            raise

        return {
            "success": True,
            "message": "Leave application approved successfully.",
            "application": application,
            "updated_balance": leave_balance
        }

    elif decision == "reject":

        application["status"] = "rejected"
        application["manager_id"] = manager_id
        application["manager_name"] = manager["name"]
        application["reviewed_at"] = datetime.now().isoformat()

        if rejection_reason:
            application["rejection_reason"] = rejection_reason

        save_json("leave_applications.json", applications)

        return {
            "success": True,
            "message": "Leave application rejected successfully.",
            "application": application
        }

    return {
        "success": False,
        "message": "Invalid review decision."
    }


def approve_leave_application(manager_id, application_id):
    """Approve a pending employee leave application."""

    return _review_leave_application(
        manager_id,
        application_id,
        "approve"
    )


def reject_leave_application(
    manager_id,
    application_id,
    rejection_reason=None
):
    """Reject a pending employee leave application."""

    return _review_leave_application(
        manager_id,
        application_id,
        "reject",
        rejection_reason
    )