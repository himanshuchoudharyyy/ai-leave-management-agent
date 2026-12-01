from tools import (
    get_manager,
    get_pending_leave_applications,
    approve_leave_application,
    reject_leave_application
)


def display_application(application):
    """Display leave application details."""

    print("\n" + "-" * 50)
    print(f"Application ID : {application['application_id']}")
    print(f"Employee ID    : {application['employee_id']}")
    print(f"Employee Name  : {application['employee_name']}")
    print(f"Leave Type     : {application['leave_type']}")
    print(f"Start Date     : {application['start_date']}")
    print(f"End Date       : {application['end_date']}")
    print(f"Total Days     : {application['total_days']}")
    print(f"Status         : {application['status']}")
    print("-" * 50)


def display_pending_applications(manager_id):
    """Display all pending applications."""

    result = get_pending_leave_applications(manager_id)

    if not result["success"]:
        print(result["message"])
        return

    applications = result["applications"]

    print(f"\nManager: {result['manager']}")
    print(f"Pending Applications: {result['total_pending']}")

    if not applications:
        print("\nNo pending leave applications.")
        return

    for application in applications:
        display_application(application)


def review_application(manager_id):
    """Allow manager to approve or reject an application."""

    application_id = input(
        "\nEnter Application ID: "
    ).strip().upper()

    print("\n1. Approve")
    print("2. Reject")
    print("3. Cancel")

    choice = input("\nSelect an option: ").strip()

    if choice == "1":

        result = approve_leave_application(
            manager_id,
            application_id
        )

    elif choice == "2":

        reason = input(
            "Enter rejection reason: "
        ).strip()

        result = reject_leave_application(
            manager_id,
            application_id,
            reason or None
        )

    elif choice == "3":
        print("\nReview cancelled.")
        return

    else:
        print("\nInvalid option.")
        return

    print(f"\nSystem: {result['message']}")

    if result["success"] and choice == "1":

        balance = result["updated_balance"]

        print("\nUpdated Leave Balance:")
        print(f"Used Leave      : {balance['used']}")
        print(f"Available Leave : {balance['available']}")


def start_manager_portal():
    """Start the manager terminal application."""

    print("\n" + "=" * 50)
    print("       EMPLOYEE LEAVE MANAGEMENT")
    print("             MANAGER PORTAL")
    print("=" * 50)

    manager_id = input("\nEnter Manager ID: ").strip().upper()

    manager = get_manager(manager_id)

    if not manager:
        print("\nAccess denied. Invalid or inactive manager.")
        return

    print(f"\nWelcome, {manager['name']}!")

    while True:

        print("\n========== MANAGER MENU ==========")
        print("1. View Pending Applications")
        print("2. Review Leave Application")
        print("3. Exit")
        print("==================================")

        choice = input("\nSelect an option: ").strip()

        if choice == "1":

            display_pending_applications(manager_id)

        elif choice == "2":

            display_pending_applications(manager_id)

            review_application(manager_id)

        elif choice == "3":

            print("\nExiting Manager Portal.")
            break

        else:

            print("\nInvalid option. Please try again.")


if __name__ == "__main__":
    try:
        start_manager_portal()

    except KeyboardInterrupt:
        print("\n\nManager portal interrupted.")