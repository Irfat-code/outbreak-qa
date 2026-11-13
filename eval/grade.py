"""Hand-grade a results CSV one question at a time, filling in manual_correct.

Shows each question, the expected answer and the model's answer, then asks:
  y = correct   p = partly correct   n = wrong   s = skip   q = save and quit

Usage:
    python -m eval.grade                         # grades eval/results.csv
    python -m eval.grade eval/runs/<file>.csv    # grades a saved run
    python -m eval.grade <file>.csv --redo       # also revisit already-graded rows

Progress is saved after every answer, so you can stop and continue later.
Prints the hand-checked accuracy at the end.
"""
import csv
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHOICES = {"y": "yes", "p": "partial", "n": "no"}


def load(path: Path) -> tuple[list[str], list[dict]]:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


def save(path: Path, fields: list[str], rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def summary(rows: list[dict]) -> str:
    graded = [r for r in rows if r.get("manual_correct") in CHOICES.values()]
    if not graded:
        return "Nothing graded yet."
    yes = sum(r["manual_correct"] == "yes" for r in graded)
    part = sum(r["manual_correct"] == "partial" for r in graded)
    no = sum(r["manual_correct"] == "no" for r in graded)
    strict = 100 * yes / len(graded)
    lenient = 100 * (yes + 0.5 * part) / len(graded)
    return (f"Graded {len(graded)}/{len(rows)}: {yes} correct, {part} partial, {no} wrong\n"
            f"Hand-checked accuracy: {strict:.0f}% fully correct "
            f"({lenient:.0f}% counting partial as half)")


def main(argv=None, ask=input) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    redo = "--redo" in args
    args = [a for a in args if a != "--redo"]
    path = Path(args[0]) if args else HERE / "results.csv"
    fields, rows = load(path)
    if "manual_correct" not in fields:
        fields.append("manual_correct")

    with open(HERE / "questions.csv", newline="", encoding="utf-8") as f:
        expected = {q["qid"]: q for q in csv.DictReader(f)}

    todo = [r for r in rows if not r.get("error") and (redo or not r.get("manual_correct"))]
    print(f"{len(todo)} answer(s) to grade in {path.name}. y/p/n, s = skip, q = quit.\n")
    wrap = lambda t: textwrap.fill(t, width=100, initial_indent="    ", subsequent_indent="    ")
    for i, r in enumerate(todo, 1):
        q = expected.get(r["qid"], {})
        print("=" * 100)
        print(f"[{i}/{len(todo)}] {r['qid']} ({r.get('type', '')})  should refuse: {q.get('should_refuse', '?')}")
        print(wrap("Q: " + r["question"]))
        print(wrap("EXPECTED: " + q.get("expected_answer", "(not in questions.csv)")))
        print(wrap("MODEL: " + r["answer"]))
        if r.get("cited_docs"):
            print(f"    cited: {r['cited_docs']}")
        while True:
            choice = ask("  grade [y/p/n/s/q]: ").strip().lower()
            if choice in CHOICES or choice in ("s", "q"):
                break
        if choice == "q":
            break
        if choice in CHOICES:
            r["manual_correct"] = CHOICES[choice]
            save(path, fields, rows)
    save(path, fields, rows)
    print("\n" + summary(rows))


if __name__ == "__main__":
    main()
