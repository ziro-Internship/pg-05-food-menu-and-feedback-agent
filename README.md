# PG-05 – Food Menu & Feedback Agent

An AI-powered food menu and feedback management agent designed to help PG residents, mess managers, and owners manage daily menus, collect resident feedback, analyze food satisfaction, and coordinate operational activities.

Built as part of the **Ziro.digital 20-Day Agent Internship**.

## 1. Project Overview

The Food Menu & Feedback Agent simplifies food management in PG accommodations and mess facilities.

Residents can check daily food menus and submit ratings and feedback. Mess managers and owners can use feedback insights to understand food quality, identify issues, and make better menu decisions.

The system combines an AI agent, database tools, document retrieval, and human approval workflows.

## 2. Who Uses It

- **Residents:** Check daily menus and submit food feedback.
- **Mess Managers:** Review feedback and understand food satisfaction.
- **Owners:** Monitor feedback trends and manage operational decisions.

## 3. Key Features

- Daily breakfast, lunch, and dinner menu lookup.
- Food search by name and category.
- Resident food rating and feedback submission.
- Feedback history and menu-based feedback lookup.
- Feedback analytics and satisfaction trends.
- Duplicate feedback prevention.
- Resident activity and rating validation.
- AI-powered conversational interaction.
- LangGraph-based agent workflow.
- Conversation memory using thread IDs.
- Human approval for sensitive actions.
- Client configuration and branding support.
- Simulated messaging and payment workflows.

## 4. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Backend development |
| LangChain | AI agent integration |
| LangGraph | Agent workflow orchestration |
| FastAPI | REST API |
| SQLite / configured database | Data management |
| Faker | Synthetic dataset generation |
| Pytest | Automated testing |
| Docker | Containerization |
| Git & GitHub | Version control |

## 5. System Architecture

The application follows an agent-based architecture.

```mermaid
flowchart TD
    A[Residents / Mess Managers / Owners]
    B[FastAPI Application]
    C[LangGraph Agent]
    D[Intent Detection]
    E[Menu Lookup Tool]
    F[Food Search Tool]
    G[Feedback Tool]
    H[Feedback Analytics]
    I[Human Approval]
    J[Messaging / Payment Tools]
    K[(Application Database)]
    L[Agent Response]

    A --> B
    B --> C
    C --> D
    D --> E
    D --> F
    D --> G
    D --> H
    E --> K
    F --> K
    G --> K
    H --> K
    D --> I
    I --> J
    J --> K
    K --> L
    L --> A
```

Sensitive operations require human authorization before execution.

## 6. Project Structure

```text
pg-05-food-menu-and-feedback-agent/
│
├── app/
│   ├── api.py
│   ├── graph.py
│   ├── state.py
│   ├── llm.py
│   ├── tools/
│   └── prompts/
│
├── config/
│   └── client.yaml
│
├── data/
│
├── evals/
│
├── scripts/
│   └── generate_data.py
│
├── tests/
│
├── docs/
│
├── ADOPTION.md
├── DATA_CARD.md
├── DATA_SCHEMA.md
├── DESIGN.md
├── EVALS.md
├── PROBLEM.md
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## 7. Installation and Setup

### Prerequisites

- Python 3.11
- Git
- VS Code (recommended)

### Clone the repository

```bash
git clone https://github.com/sharandeep123-svg/pg-05-food-menu-and-feedback-agent.git
cd pg-05-food-menu-and-feedback-agent
```

### Create a virtual environment

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure environment variables

Create a local `.env` file using `.env.example` if available.

Add the required model configuration and API key when using an external LLM.

Never commit API keys or secrets.

## 8. Generate Dataset

```bash
python scripts/generate_data.py --rows 200
```

The project uses synthetic data for demonstration and testing.

## 9. Run the Application

### Run the agent

```bash
python -m app.graph
```

### Start the FastAPI server

```bash
uvicorn app.api:app --reload
```

The API will be available at:

http://localhost:8000

Interactive API documentation:

http://localhost:8000/docs

## 10. Human Approval and Security

The agent applies approval controls to sensitive operations.

Examples include:

- Submitting actions that require approval.
- Sending messages.
- Payment-related operations.
- Weekly menu broadcast workflows.

The agent does not execute protected actions without the required authorization.

Additional validation includes:

- Duplicate feedback prevention.
- Inactive resident restrictions.
- Rating validation.
- Request validation.
- Approval reuse prevention.
- Client configuration validation.

## 11. Client Adoption

The project includes a multi-client adoption kit.

It supports separate client configurations, branding, and feature settings.

See `ADOPTION.md` for the adoption guide.

## 12. Testing and Evaluation

Automated tests are implemented using Pytest.

Run the test suite:

```bash
pytest -v
```

Latest verified test result:

**56 passed, 0 failed.**

Two FastAPI deprecation warnings were reported during testing.

Run evaluation scripts:

```bash
python evals/run_evals.py
```

Refer to `EVALS.md` for evaluation details.

## 13. Deployment

The repository includes Docker configuration.

To build and run:

```bash
docker compose up --build
```

## 14. Demo Video

**Project demonstration:** [Add your 5-minute demo video link here]

The demonstration covers:

- Project introduction.
- Daily menu lookup.
- Resident feedback submission.
- Feedback analysis.
- Approval workflow.
- Testing and project results.

## 15. Architecture Documentation

See `DESIGN.md` and `docs/architecture.md` for additional architecture information.

## 16. Future Improvements

- Improved conversational user experience.
- More detailed food satisfaction analytics.
- Automated weekly menu recommendations.
- Enhanced client onboarding.
- Production database integration.
- Improved monitoring and evaluation.

## 17. Repository

GitHub: https://github.com/sharandeep123-svg/pg-05-food-menu-and-feedback-agent

## 18. Author

**Sharandeep Kotte**

Ziro.digital – Food Menu & Feedback Agent Challenge

---

**Project Status:** Day 18 – Demo and Documentation