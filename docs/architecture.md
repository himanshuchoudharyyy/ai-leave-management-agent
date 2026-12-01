# Employee Leave Management Agent — System Architecture

## 1. Architecture Overview

The Employee Leave Management Agent uses a Python-based architecture integrated with Google's Gemini API.

The system is divided into two main workflows:

1. Employee Leave Management — AI-powered employee interaction.
2. Manager Approval — Python-controlled application review and approval.

Gemini handles natural-language understanding and tool selection. Python executes the business logic and controls employee confirmation and manager approval.

## 2. High-Level System Architecture

```mermaid
flowchart TD
    A[Employee] --> B[Employee Portal]
    B --> C[main.py]
    C --> D[EmployeeLeaveAgent]

    D <--> E[Gemini API]
    E -->|Function Call| D

    D --> F[Python Tool Executor]

    F --> G[Leave Management Tools]

    G --> H[(JSON Data Storage)]

    H --> G
    G --> F
    F --> D
    D --> E
    E --> I[Final AI Response]
    I --> B

    B --> J[Employee Confirmation]
    J --> K[Pending Approval]

    L[Manager] --> M[Manager Portal]
    M --> N[Manager Authentication]
    N --> O[Pending Applications]
    O --> P[Approve or Reject]

    P --> Q[Update Application Status]
    P --> R[Update Leave Balance if Approved]

    Q --> H
    R --> H
```

## 3. Employee Agent Architecture

### Main Components

| Component | Responsibility |
|---|---|
| main.py | Employee terminal interface |
| agent.py | AI agent and function-calling loop |
| gemini_client.py | Gemini API communication |
| config.py | Loads API configuration |
| tools.py | Executes leave management operations |
| data/ | Stores employee and leave information |

### Gemini Function-Calling Workflow

The agent uses a manual function-calling implementation.

```mermaid
sequenceDiagram
    participant Employee
    participant Agent
    participant Gemini
    participant PythonTools
    participant JSON

    Employee->>Agent: Ask leave-related question
    Agent->>Gemini: Send message and tool declarations
    Gemini-->>Agent: Return function call
    Agent->>PythonTools: Execute selected function
    PythonTools->>JSON: Read or validate data
    JSON-->>PythonTools: Return data
    PythonTools-->>Agent: Return tool result
    Agent->>Gemini: Send function response
    Gemini-->>Agent: Generate final answer
    Agent-->>Employee: Display response
```

### Available Tools

The Gemini agent has access to five declared functions:

1. `check_leave_balance()`
2. `check_holidays()`
3. `get_leave_policy()`
4. `calculate_leave_days()`
5. `prepare_leave_request()`

The Python application controls employee identity and injects the authenticated employee ID into relevant operations.

Employee confirmation is handled separately by Python and is not exposed as a Gemini function.

## 4. Employee Leave Application Lifecycle

```mermaid
flowchart TD
    A[Employee Requests Leave] --> B[Gemini Understands Request]
    B --> C[Prepare Leave Request]
    C --> D[Validate Employee and Leave Type]
    D --> E[Validate Dates and Policy]
    E --> F[Check Leave Balance]
    F --> G{Validation Successful?}

    G -->|No| H[Return Validation Error]
    G -->|Yes| I[Create Pending Confirmation]

    I --> J[Ask Employee for Confirmation]

    J --> K{Employee Decision}

    K -->|No| L[Cancelled]
    K -->|Yes| M[Submit Application]

    M --> N[Pending Manager Approval]
```

### Application Statuses

| Status | Meaning |
|---|---|
| awaiting_employee_confirmation | Application prepared, awaiting employee response |
| pending_approval | Employee confirmed and submitted the request |
| approved | Manager approved the request |
| rejected | Manager rejected the request |
| cancelled | Employee cancelled the request |

## 5. Manager Approval Architecture

The Manager Portal is implemented separately in `manager.py`.

It does not require Gemini.

```mermaid
flowchart TD
    A[Manager] --> B[manager.py]
    B --> C[Validate Manager ID]
    C --> D{Authorized?}

    D -->|No| E[Access Denied]
    D -->|Yes| F[Retrieve Pending Applications]

    F --> G[Select Application]
    G --> H{Manager Decision}

    H -->|Approve| I[Validate Current Leave Balance]
    I --> J[Check Approved Date Overlaps]
    J --> K[Mark Application Approved]
    K --> L[Deduct Leave Balance]

    H -->|Reject| M[Mark Application Rejected]
    M --> N[No Balance Deduction]

    L --> O[Save Updated JSON Data]
    N --> O
```

### Approval Rules

- Only active managers can review applications.
- Only employee-confirmed applications can be reviewed.
- Applications must be pending approval.
- Leave balance is deducted only after approval.
- Rejected applications do not affect leave balances.
- Duplicate approval attempts are rejected.
- Manager ID and review timestamp are recorded.

## 6. Data Storage Architecture

The project currently uses JSON files for data storage.

| File | Stored Information |
|---|---|
| employees.json | Employee details |
| managers.json | Manager details |
| leave_balances.json | Leave entitlements and balances |
| leave_policy.json | Leave policies and restrictions |
| holidays.json | Company holiday records |
| leave_applications.json | Leave application history and status |

### Data Flow

- Employee information is retrieved from `employees.json`.
- Leave balances are retrieved from `leave_balances.json`.
- Policies are retrieved from `leave_policy.json`.
- Holiday information is retrieved from `holidays.json`.
- Leave applications are stored in `leave_applications.json`.
- Manager information is retrieved from `managers.json`.

## 7. Gemini Model Fallback

The Gemini client supports two configured models:

- Primary model
- Fallback model

When a retryable API error occurs, the application attempts to use the fallback model.

The fallback mechanism handles selected HTTP errors, including 408, 429, 500, 502, 503 and 504.

## 8. Security and Business Logic Controls

The application separates AI reasoning from critical business operations.

| Operation | Controller |
|---|---|
| Understand employee questions | Gemini |
| Select available tools | Gemini |
| Execute business operations | Python |
| Determine employee identity | Python |
| Confirm leave submission | Python |
| Authenticate demo manager ID | Python |
| Approve or reject applications | Python |
| Deduct leave balances | Python |

This separation prevents Gemini from independently submitting or approving leave applications.

## 9. Current Architecture Limitations

The current implementation is a functional learning prototype.

- JSON files are used instead of a transactional database.
- Employee and manager IDs are demonstration-level identity checks.
- Password-based authentication is not implemented.
- Concurrent transaction handling is not implemented.
- Sample employee and holiday data are illustrative.

For enterprise deployment, database transactions, secure authentication, role-based authorization, audit logging and concurrency controls should be added.