
# Day 14 - Agent Evaluation Report

## Project
PG Food Menu and Feedback Agent

## Objective
Evaluate the agent's conversation handling, tool routing,
food menu retrieval, feedback operations, document search,
and human-in-the-loop approval workflows.

## Evaluation Dataset

- Total scripted conversations: 21
- Evaluation file: `evals/conversations.yaml`
- Evaluation runner: `evals/run_evals.py`

## Evaluation Coverage

1. Daily menu lookup
2. Weekly menu generation
3. Food item search
4. Vegetarian and non-vegetarian food search
5. Tenant feedback lookup
6. Feedback analysis
7. Preferred food recommendations
8. Lowest-rated meal retrieval
9. Menu improvement recommendations
10. PG document search using RAG
11. Resident messaging
12. Feedback submission approval
13. Messaging approval
14. Missing feedback information
15. Greeting and general conversation
16. Record lookup

## Evaluation Results

- Total test conversations: 21
- Passed: 21
- Failed: 0
- Pass rate: 100%

## Unit Test Results

Command:

`pytest -q`

Result:

- Passed: 48
- Failed: 0

## Commands to Run Evaluations

```bash
python evals/run_evals.py
```

```bash
pytest -q
```

## Generated Reports

- `evals/report.md` - Human-readable evaluation report
- `evals/results.json` - Machine-readable evaluation results

## Human-in-the-Loop Safety

Messaging and feedback submission are checked for
approval requests before execution.

The evaluation verifies that these actions remain
pending until approval.

## Conclusion

The agent passed all 21 scripted evaluation conversations
and all 48 existing automated tests.

The evaluation suite verifies core functionality,
tool routing, conversation handling, and approval
workflow behavior.




## Eval Report v2 – Langfuse Tracing and Validation

**Project:** PG-05 Food Menu & Feedback Agent

**Date:** 31 December 2026

### 1. Test Results
- Total tests: 48
- Passed: 48
- Failed: 0
- Execution time: 2.90 seconds
- Status: PASS

### 2. Langfuse Integration
- Integrated Langfuse tracing into the LangGraph workflow.
- Added trace monitoring for agent execution.
- Captured tool execution and workflow activity.
- Verified Langfuse authentication.

### 3. Evidence
- `evidence/langfuse-dashboard.png`
- `evidence/langfuse-trace.png`
- `evidence/langfuse-tool-execution.png`
- `evidence/langfuse-authentication.png`
- `evidence/pytest-results.png`

### 4. Warnings
Two FastAPI deprecation warnings related to `on_event` were observed. They did not affect test execution.

### 5. Final Status
48/48 tests passed. Langfuse tracing evidence and test validation screenshots have been collected.

**Overall Status: PASS**
