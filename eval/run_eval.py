"""Run every question, compare to the gold SQL result, report accuracy."""
import sys
import time
from datetime import date, datetime
from numbers import Number
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).parent))

from llm import MODEL  # noqa: E402
from pipeline import ask, run_query  # noqa: E402
from questions import QUESTIONS  # noqa: E402
from sql_guard import validate_sql  # noqa: E402

DELAY_SECONDS = 6  # keeps us under free-tier rate limits


def norm(x):
    if x is None or (isinstance(x, float) and x != x):
        return "None"
    if hasattr(x, "isoformat") or isinstance(x, (date, datetime)):
        return str(x)[:10]
    if isinstance(x, Number) and not isinstance(x, bool):
        return f"{round(float(x), 1):.1f}"
    return str(x).strip()


def columns(df):
    return [sorted(norm(v) for v in df[c]) for c in df.columns]


def results_match(gold_df, got_df):
    """Same number of rows, and every gold column appears in the result.
    Extra columns in the answer are allowed. Numbers compared to 1 decimal."""
    if len(gold_df) != len(got_df):
        return False
    got_cols = columns(got_df)
    return all(col in got_cols for col in columns(gold_df))


def ask_with_retry(question, tries=3):
    for i in range(tries):
        try:
            return ask(question)
        except Exception as e:  # API/rate-limit errors
            print(f"   API error ({str(e)[:80]}), waiting 20s...")
            time.sleep(20)
    return {"sql": None, "df": None, "error": "API failure", "retried": False}


def main():
    rows, passed_count = [], 0
    for q in QUESTIONS:
        r = ask_with_retry(q["question"])
        if q.get("expect") == "refuse":
            ok = r["error"] is not None and r["df"] is None
            gold_note = "(should refuse)"
        else:
            gold_df = run_query(validate_sql(q["gold"]))
            ok = r["error"] is None and results_match(gold_df, r["df"])
            gold_note = q["gold"]
        passed_count += ok
        print(f"{'PASS' if ok else 'FAIL'}  #{q['id']:<2} {q['question']}")
        rows.append((q, r, ok, gold_note))
        time.sleep(DELAY_SECONDS)

    total = len(QUESTIONS)
    acc = 100 * passed_count / total
    retried = sum(1 for _, r, _, _ in rows if r.get("retried"))
    print(f"\nAccuracy: {passed_count}/{total} = {acc:.1f}%   (self-corrected: {retried})")

    lines = [
        "# Evaluation results", "",
        f"- Model: `{MODEL}`",
        f"- Accuracy: **{passed_count}/{total} ({acc:.1f}%)**",
        f"- Queries that needed the error-retry: {retried}", "",
        "| # | Question | Result |", "|---|---|---|",
    ]
    for q, r, ok, _ in rows:
        lines.append(f"| {q['id']} | {q['question']} | {'PASS' if ok else 'FAIL'} |")
    fails = [(q, r, g) for q, r, ok, g in rows if not ok]
    if fails:
        lines += ["", "## Failed cases", ""]
        for q, r, g in fails:
            lines += [f"### #{q['id']}: {q['question']}", "",
                      f"Error: {r.get('error')}", "",
                      "Generated SQL:", "```sql", str(r.get("sql")), "```",
                      "Expected SQL:", "```sql", str(g), "```", ""]
    (Path(__file__).parent / "results.md").write_text("\n".join(lines), encoding="utf-8")
    print("Saved eval/results.md")


if __name__ == "__main__":
    main()