from agent import EmployeeLeaveAgent


def display_welcome():

    print("\n" + "=" * 50)
    print("       EMPLOYEE LEAVE MANAGEMENT AGENT")
    print("=" * 50)


def start_application():

    display_welcome()

    employee_id = input("\nEnter your Employee ID: ").strip().upper()

    try:
        agent = EmployeeLeaveAgent(employee_id)

    except ValueError as exc:
        print(f"\nAccess denied: {exc}")
        return

    print(f"\nWelcome, {agent.employee_name}!")

    print("\nYou can ask questions about:")
    print("- Leave balances")
    print("- Leave policies")
    print("- Company holidays")
    print("- Working-day calculations")
    print("- Leave applications")

    print("\nType 'exit' or 'quit' to end the session.")
    print("-" * 50)

    while True:

        try:
            message = input("\nYou: ").strip()

            if not message:
                continue

            # Exit the conversation.
            if message.lower() in ["exit", "quit"]:
                print("\nThank you for using the Leave Management Agent.")
                break

            # Handle pending confirmation directly through Python.
            if agent.pending_application:

                result = agent.confirm_pending_request(message)

                print("\nSystem:", result["message"])

                if result["success"]:

                    if result["message"] == "Leave application submitted successfully.":
                        print("Application Status: Pending Manager Approval")

                    elif result["message"] == "Leave request cancelled.":
                        print("Application Status: Cancelled")

                continue

            # Send normal employee questions to Gemini.
            response = agent.respond(message)

            print(f"\nAI: {response}")

            # Display the pending application ID when available.
            if agent.pending_application:
                print(
                    "\nSystem: Please enter YES to submit "
                    "or NO to cancel your application."
                )

        except KeyboardInterrupt:
            print("\n\nSession interrupted.")
            break

        except Exception as exc:
            print(f"\nAn unexpected error occurred: {exc}")


if __name__ == "__main__":
    start_application()