import json

from google.genai import types

from gemini_client import gemini_client
from tools import (
    get_employee,
    check_leave_balance,
    check_holidays,
    get_leave_policy,
    calculate_leave_days,
    prepare_leave_request,
    confirm_leave_request,
)


SYSTEM_INSTRUCTION = """
You are an Employee Leave Management AI Assistant.

Your responsibilities:
1. Answer employee questions about leave balances.
2. Explain company leave policies.
3. Check company holidays.
4. Calculate working days.
5. Help employees prepare leave applications.

IMPORTANT RULES:

- Always use the available tools for employee-specific information.
- Never invent leave balances, policies, or holiday information.
- The employee identity is controlled by the Python application.
- Do not ask the employee for their employee ID.
- Explain leave requirements clearly.
- Before preparing a leave application, collect the leave type,
  start date, and end date.
- Never claim that a leave application is submitted merely because
  it has been prepared.
- Employee confirmation is required before submission.
- Manager approval is a separate requirement.
- Never claim that leave is approved unless an approval system
  explicitly confirms it.
"""


# ==================================================
# GEMINI TOOL DECLARATIONS
# ==================================================

LEAVE_TOOLS = types.Tool(
    function_declarations=[

        types.FunctionDeclaration(
            name="check_leave_balance",
            description=(
                "Check the current employee's available leave balance. "
                "Use this when the employee asks about remaining leave."
            ),
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "leave_type": types.Schema(
                        type="STRING",
                        description=(
                            "Optional leave type: casual_leave, "
                            "sick_leave, or earned_leave."
                        ),
                        nullable=True,
                    )
                },
            ),
        ),

        types.FunctionDeclaration(
            name="check_holidays",
            description=(
                "Retrieve company holidays within a specified date range."
            ),
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "start_date": types.Schema(
                        type="STRING",
                        description="Start date in YYYY-MM-DD format.",
                    ),
                    "end_date": types.Schema(
                        type="STRING",
                        description="End date in YYYY-MM-DD format.",
                    ),
                },
                required=["start_date", "end_date"],
            ),
        ),

        types.FunctionDeclaration(
            name="get_leave_policy",
            description=(
                "Retrieve company leave policy and rules."
            ),
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "leave_type": types.Schema(
                        type="STRING",
                        description=(
                            "Optional leave type: casual_leave, "
                            "sick_leave, or earned_leave."
                        ),
                        nullable=True,
                    )
                },
            ),
        ),

        types.FunctionDeclaration(
            name="calculate_leave_days",
            description=(
                "Calculate the number of working days between "
                "two dates, excluding weekends and company holidays."
            ),
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "start_date": types.Schema(
                        type="STRING",
                        description="Start date in YYYY-MM-DD format.",
                    ),
                    "end_date": types.Schema(
                        type="STRING",
                        description="End date in YYYY-MM-DD format.",
                    ),
                },
                required=["start_date", "end_date"],
            ),
        ),

        types.FunctionDeclaration(
            name="prepare_leave_request",
            description=(
                "Validate and prepare an employee leave application. "
                "This does not submit the application. "
                "Python will request employee confirmation separately."
            ),
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "leave_type": types.Schema(
                        type="STRING",
                        description=(
                            "casual_leave, sick_leave, or earned_leave."
                        ),
                    ),
                    "start_date": types.Schema(
                        type="STRING",
                        description="Start date in YYYY-MM-DD format.",
                    ),
                    "end_date": types.Schema(
                        type="STRING",
                        description="End date in YYYY-MM-DD format.",
                    ),
                },
                required=[
                    "leave_type",
                    "start_date",
                    "end_date",
                ],
            ),
        ),
    ]
)


# ==================================================
# EMPLOYEE LEAVE AGENT
# ==================================================

class EmployeeLeaveAgent:

    def __init__(self, employee_id):

        employee = get_employee(employee_id)

        if not employee:
            raise ValueError("Invalid or inactive employee.")

        self.employee_id = employee_id
        self.employee_name = employee["name"]

        self.history = []

        self.pending_application = None

        self.max_tool_rounds = 5

        self.model_config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=[LEAVE_TOOLS],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(
                disable=True
            ),
            temperature=0.2,
        )

    # ------------------------------------------------
    # TOOL EXECUTION
    # ------------------------------------------------

    def execute_tool(self, function_name, arguments):

        arguments = dict(arguments or {})

        # Employee identity is injected by Python.
        # Gemini cannot choose another employee.

        if function_name == "check_leave_balance":

            return check_leave_balance(
                self.employee_id,
                arguments.get("leave_type"),
            )

        elif function_name == "check_holidays":

            return check_holidays(
                arguments["start_date"],
                arguments["end_date"],
            )

        elif function_name == "get_leave_policy":

            return get_leave_policy(
                arguments.get("leave_type")
            )

        elif function_name == "calculate_leave_days":

            return calculate_leave_days(
                arguments["start_date"],
                arguments["end_date"],
            )

        elif function_name == "prepare_leave_request":

            if self.pending_application:
                return {
                    "success": False,
                    "message": (
                        "Another leave request is awaiting "
                        "employee confirmation."
                    ),
                }

            result = prepare_leave_request(
                employee_id=self.employee_id,
                leave_type=arguments["leave_type"],
                start_date=arguments["start_date"],
                end_date=arguments["end_date"],
            )

            if result.get("success"):
                self.pending_application = (
                    result["application"]["application_id"]
                )

            return result

        return {
            "success": False,
            "message": "Unknown or unauthorized tool.",
        }

    # ------------------------------------------------
    # GEMINI FUNCTION-CALLING LOOP
    # ------------------------------------------------

    def respond(self, message):

        self.history.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=message)],
            )
        )

        for _ in range(self.max_tool_rounds):

            response = gemini_client.generate_content(
                contents=self.history,
                config=self.model_config,
            )

            if not response.candidates:
                return "I could not generate a response. Please try again."

            model_content = response.candidates[0].content

            self.history.append(model_content)

            function_calls = [
                part.function_call
                for part in model_content.parts
                if part.function_call
            ]

            # No tool calls: return Gemini's final response.

            if not function_calls:

                return response.text or (
                    "I could not generate a text response."
                )

            function_response_parts = []

            for function_call in function_calls:

                function_name = function_call.name
                arguments = dict(function_call.args or {})

                print(f"\nExecuting tool: {function_name}")

                try:
                    result = self.execute_tool(
                        function_name,
                        arguments,
                    )

                except (KeyError, TypeError, ValueError) as exc:

                    result = {
                        "success": False,
                        "message": f"Invalid tool arguments: {exc}",
                    }

                print("Tool execution completed.")

                function_response_parts.append(
                    types.Part.from_function_response(
                        name=function_name,
                        response={
                            "result": result,
                        },
                    )
                )

            self.history.append(
                types.Content(
                    role="user",
                    parts=function_response_parts,
                )
            )

        return (
            "The request required too many tool operations. "
            "Please try a simpler question."
        )

    # ------------------------------------------------
    # PYTHON-CONTROLLED EMPLOYEE CONFIRMATION
    # ------------------------------------------------

    def confirm_pending_request(self, employee_answer):

        if not self.pending_application:

            return {
                "success": False,
                "message": "No pending leave request.",
            }

        answer = employee_answer.strip().lower()

        if answer not in ["yes", "y", "no", "n"]:

            return {
                "success": False,
                "message": (
                    "Please enter yes or no."
                ),
            }

        confirmed = answer in ["yes", "y"]

        result = confirm_leave_request(
            employee_id=self.employee_id,
            application_id=self.pending_application,
            employee_confirmed=confirmed,
        )

        if result["success"]:
            self.pending_application = None

        return result