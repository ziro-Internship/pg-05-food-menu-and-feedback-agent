
"""Run scripted agent evaluations and generate reports."""

import json
import sys
from pathlib import Path

import yaml
from langchain_core.messages import AIMessage, HumanMessage

ROOT = Path(__file__).resolve().parents[1]
EVAL_DIR = ROOT / "evals"

sys.path.insert(0, str(ROOT))

from app.graph import build_graph


def check(case: dict, out: dict) -> list[str]:
    problems = []

    messages = out.get("messages", [])

    reply = (
        str(messages[-1].content).lower()
        if messages
        else ""
    )

    for word in case.get("expect_text", []):
        if word.lower() not in reply:
            problems.append(
                f"reply is missing '{word}'"
            )

    tool_calls = [
        call["name"]
        for message in messages
        if isinstance(message, AIMessage)
        for call in message.tool_calls
    ]

    expected_tool = case.get("expect_tool")

    if expected_tool and expected_tool not in tool_calls:
        problems.append(
            f"tool {expected_tool} was not called"
        )

    expected_pending = case.get("expect_pending")

    if expected_pending:
        actual_pending = (
            out.get("pending_action") or {}
        ).get("name")

        if actual_pending != expected_pending:
            problems.append(
                f"expected approval for {expected_pending}"
            )

    return problems, tool_calls


def main() -> int:
    cases = yaml.safe_load(
        (EVAL_DIR / "conversations.yaml").read_text(
            encoding="utf-8"
        )
    )

    graph = build_graph()

    results = []
    passed = 0

    for case in cases:

        out = graph.invoke(
            {
                "messages": [
                    HumanMessage(content=case["say"])
                ]
            },
            {
                "configurable": {
                    "thread_id": f"eval-{case['id']}"
                }
            },
        )

        problems, tool_calls = check(case, out)

        status = "PASS" if not problems else "FAIL"

        if status == "PASS":
            passed += 1

        results.append({
            "id": case["id"],
            "input": case["say"],
            "status": status,
            "expected_tool": case.get("expect_tool"),
            "actual_tool_calls": tool_calls,
            "expected_pending": case.get("expect_pending"),
            "issues": problems,
        })

    total = len(cases)
    failed = total - passed
    rate = round(100 * passed / max(total, 1), 2)

    # Generate machine-readable JSON results.
    report_data = {
        "total": total,
        "passed": passed,
        "failed": failed,
        "pass_rate": rate,
        "results": results,
    }

    (EVAL_DIR / "results.json").write_text(
        json.dumps(
            report_data,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Generate Markdown evaluation report.
    rows = [
        "# Eval report",
        "",
        f"Pass rate: **{rate}%** ({passed}/{total})",
        "",
        "| Case | Result | Notes |",
        "|---|---|---|",
    ]

    for result in results:
        notes = "; ".join(result["issues"])
        rows.append(
            f"| {result['id']} | {result['status']} | {notes} |"
        )

    markdown = "\n".join(rows) + "\n"

    (EVAL_DIR / "report.md").write_text(
        markdown,
        encoding="utf-8",
    )

    print(markdown)
    print(f"JSON results saved: {EVAL_DIR / 'results.json'}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
