"""Runs the questions in cases.json and counts how often the model picks the right metric and period."""
import json
from pathlib import Path

from ask import MODEL, ask_model, read_choice


def main(ask=ask_model):
    cases = json.loads(Path(__file__).with_name("cases.json").read_text())
    result = {"right": 0, "wrong number shown": 0, "refused but could answer": 0}
    for case in cases:
        choice = read_choice(ask(case["question"]))
        expected = tuple(case["expected"]) if case["expected"] else None
        if choice == expected:
            name = "right"
        elif choice is None:
            name = "refused but could answer"
        else:
            name = "wrong number shown"  # the worst case: a real number for another question
        result[name] += 1
        print(f"{name:<26}{case['question']}  ->  {choice}")
    print(f"\nModel {MODEL}: {len(cases)} questions")
    for name, count in result.items():
        print(f"{name}: {count}")
    return result


if __name__ == "__main__":
    main()
