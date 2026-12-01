# AI-Powered Employee Leave Management Agent

An AI-powered Employee Leave Management System built using Python and Google's Gemini API. The application uses Gemini function calling to understand employee queries, select appropriate tools, and interact with a Python-based leave management system.

The system supports employee leave inquiries, leave application preparation, employee confirmation, and a separate manager approval workflow.

## 1. Project Objectives

The objective is to develop an AI agent that can:

- Answer employee questions about leave balances.
- Retrieve company leave policies.
- Check company holidays.
- Calculate working days.
- Prepare and validate leave applications.
- Obtain explicit employee confirmation before submission.
- Allow managers to review, approve, or reject leave applications.
- Update leave balances only after manager approval.

## 2. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Google Gemini API | LLM and AI reasoning |
| Gemini Function Calling | Dynamic tool selection |
| Google Gen AI SDK | Gemini API integration |
| python-dotenv | Environment configuration |
| JSON | Data storage |
| Pytest | Automated testing |

## 3. System Architecture

The application has two separate interfaces:

- Employee Portal: Gemini-powered conversational interface.
- Manager Portal: Python-based approval interface.

### Architecture Diagram

```mermaid
flowchart TD
    A[Employee] --> B[Employee Portal - main.py]
    B --> C[EmployeeLeaveAgent]
    C --> D[Gemini API]

    D -->|Selects Function| E[Python Tool Executor]

    E --> F[Leave Management Tools]
    F --> G[(JSON Data Storage)]

    G --> H[Tool Results]
    H --> D
    D --> I[AI Response]

    I --> B
    B --> J[Employee Confirmation]

    J --> K[Pending Manager Approval]

    L[Manager] --> M[Manager Portal - manager.py]
    M --> N[Manager Authentication]
    N --> O[Review Leave Application]

    O --> P{Manager Decision}

    P -->|Approve| Q[Update Leave Balance]
    P -->|Reject| R[Mark Application Rejected]

    Q --> G
    R --> G
```

## 4. AI Agent Workflow

The application uses a manual Gemini function-calling loop.

The workflow follows:

1. Think: Gemini understands the employee's request.
2. Act: Gemini selects an appropriate Python function.
3. Execute: Python executes the selected function.
4. Observe: Tool results are returned to Gemini.
5. Respond: Gemini generates a response using the results.

The agent supports a maximum of five tool-operation rounds per response.

### Available Gemini Tools

| Tool | Description |
|---|---|
| check_leave_balance | Retrieves employee leave balances |
| check_holidays | Checks company holidays |
| get_leave_policy | Retrieves leave policies |
| calculate_leave_days | Calculates working days |
| prepare_leave_request | Validates and prepares leave applications |

Employee identity is controlled by Python rather than Gemini.

Employee confirmation is also handled separately by Python. The confirmation function is not exposed as a Gemini tool.

## 5. Employee Leave Workflow

1. Employee enters their Employee ID.
2. Python validates that the employee exists and is active.
3. Employee interacts with the Gemini agent.
4. Gemini selects the appropriate tools.
5. Python executes the business logic.
6. For a leave request, the system validates dates, balance, policy rules, and overlapping applications.
7. The application is prepared.
8. Employee enters YES to submit or NO to cancel.
9. A confirmed application moves to `pending_approval`.

Employee confirmation does not mean the leave has been approved.

## 6. Manager Approval Workflow

The manager uses a separate terminal interface.

1. Manager enters their Manager ID.
2. Python validates the manager record.
3. Manager views pending applications.
4. Manager selects an application.
5. Manager approves or rejects it.

### Approval

- Application status changes to `approved`.
- Manager details and review timestamp are recorded.
- Used leave increases.
- Available leave decreases.

### Rejection

- Application status changes to `rejected`.
- Manager details and review timestamp are recorded.
- Employee leave balance remains unchanged.

Duplicate approvals are prevented.

## 7. Project Structure

```text
ai-leave-management-agent/
â”‚
â”œâ”€â”€ agent.py
â”œâ”€â”€ config.py
â”œâ”€â”€ gemini_client.py
â”œâ”€â”€ main.py
â”œâ”€â”€ manager.py
â”œâ”€â”€ tools.py
â”‚
â”œâ”€â”€ data/
â”‚   â”œâ”€â”€ employees.json
â”‚   â”œâ”€â”€ managers.json
â”‚   â”œâ”€â”€ leave_balances.json
â”‚   â”œâ”€â”€ leave_policy.json
â”‚   â”œâ”€â”€ holidays.json
â”‚   â””â”€â”€ leave_applications.json
â”‚
â”œâ”€â”€ tests/
â”‚   â””â”€â”€ test_tools.py
â”‚
â”œâ”€â”€ docs/
â”‚
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ .gitignore
â”œâ”€â”€ .env
â””â”€â”€ README.md
```

### Main Files

| File | Responsibility |
|---|---|
| agent.py | Gemini agent and manual function-calling loop |
| gemini_client.py | Gemini API client and model fallback |
| config.py | Environment configuration |
| tools.py | Leave business logic and manager operations |
| main.py | Employee terminal interface |
| manager.py | Manager terminal interface |
| data/ | JSON-based application data |
| tests/ | Automated test cases |

## 8. Installation and Setup

### Prerequisites

- Python 3.11 or newer
- Google Gemini API key
- Git

### Step 1: Clone the Repository

```bash
git clone https://github.com/himanshuchoudharyyy/ai-leave-management-agent.git
```

```bash
cd ai-leave-management-agent
```

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
```

### Step 3: Activate the Virtual Environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure Environment Variables

Create a `.env` file in the project root.

Add:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_primary_model
GEMINI_FALLBACK_MODEL=your_fallback_model
```

Replace the placeholder values with your actual Gemini API key and configured model identifiers.

Never commit your `.env` file to GitHub.

## 9. Running the Application

### Employee Portal

Run:

```bash
python main.py
```

Enter a valid Employee ID when prompted.

Example:

```text
EMP001
```

You can ask questions such as:

- How many casual leaves do I have?
- Explain the sick leave policy.
- What are the company holidays?
- Calculate my working days between two dates.
- I want to apply for casual leave from 2026-12-10 to 2026-12-11.

For a prepared leave request, the application asks for explicit YES or NO confirmation.

### Manager Portal

Run:

```bash
python manager.py
```

Enter the configured Manager ID.

Example:

```text
MGR001
```

Manager menu:

```text
1. View Pending Applications
2. Review Leave Application
3. Exit
```

The manager can review applications and approve or reject them.

## 10. Automated Testing

The project uses Pytest.

Run all tests:

```bash
python -m pytest -v
```

The current implementation contains 22 automated tests covering:

- Employee validation
- Leave balance retrieval
- Leave policy retrieval
- Holiday checking
- Working-day calculation
- Invalid dates
- Insufficient leave balance
- Duplicate leave requests
- Employee confirmation
- Employee cancellation
- Manager authorization
- Pending application retrieval
- Leave approval and rejection
- Leave balance deduction
- Duplicate approval prevention

**Latest test result: 22 passed.**

## 11. Gemini Model Fallback

The Gemini client supports a primary and fallback model.

If the primary model encounters a retryable API error, the client attempts the configured fallback model.

Retryable HTTP status codes:

- 408
- 429
- 500
- 502
- 503
- 504

Other API errors are raised rather than automatically triggering fallback.

## 12. Data Storage

The application currently uses JSON files for storing:

- Employee records
- Manager records
- Leave balances
- Leave policies
- Company holidays
- Leave applications

The JSON-based implementation is intended for demonstration and learning purposes.

For production deployment, a database with transactional operations, stronger authentication, access controls, and audit logging would be required.

## 13. Security and Limitations

- Employee and manager identity checks currently use configured IDs, not password-based authentication.
- The manager account is a demonstration account.
- JSON storage is not designed for concurrent enterprise transactions.
- Sample employee records and holiday information are demonstration data.
- Gemini responses are constrained by Python-controlled tools for business operations.
- Manager approval is separate from the AI agent.

## 14. Future Improvements

Potential enhancements include:

- Database integration using PostgreSQL.
- Secure employee and manager authentication.
- Role-based access control.
- Email notifications.
- Manager approval notifications.
- Leave application audit history.
- Integration with enterprise HR systems.
- Web-based user interface.

## 15. Author

Developed as part of the AI Agent Development Assignment.
