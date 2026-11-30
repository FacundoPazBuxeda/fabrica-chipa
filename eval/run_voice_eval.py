"""Compare the rule-based parser with the LLM extractor on the voice command set.

Usage (from the repository root):
    python eval/run_voice_eval.py                 # rule-based parser only
    python eval/run_voice_eval.py --llm           # also the LLM (VOICE_LLM_PROVIDER + its API key)
    python eval/run_voice_eval.py --llm --json eval/results.json

Scoring: per-field accuracy (action, product, quantity, unit) and exact match
(all four fields right). Quantities match within 1e-6; a null expected value
only matches a null prediction.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.voice_parser import parse_voice_command  # noqa: E402

DATASET = ROOT / "eval" / "voice_commands.jsonl"
CATALOG = [
    "Harina de Mandioca",
    "Queso Paraguay",
    "Huevos",
    "Leche",
    "Sal",
    "Manteca",
    "Chipa Tradicional",
]
FIELDS = ("accion", "producto", "cantidad", "unidad")


def load_cases() -> list[dict]:
    with DATASET.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def field_ok(field: str, expected, predicted) -> bool:
    if expected is None or predicted is None:
        return expected is None and predicted is None
    if field == "cantidad":
        return abs(float(expected) - float(predicted)) < 1e-6
    return expected == predicted


def score(cases: list[dict], predict) -> dict:
    per_field = dict.fromkeys(FIELDS, 0)
    exact = 0
    errors = []
    started = time.perf_counter()
    for case in cases:
        prediction = predict(case["texto"])
        oks = {f: field_ok(f, case["esperado"][f], prediction.get(f)) for f in FIELDS}
        for f, ok in oks.items():
            per_field[f] += ok
        if all(oks.values()):
            exact += 1
        else:
            errors.append({
                "id": case["id"],
                "texto": case["texto"],
                "esperado": case["esperado"],
                "obtenido": {f: prediction.get(f) for f in FIELDS},
            })
    n = len(cases)
    return {
        "cases": n,
        "field_accuracy": {f: round(per_field[f] / n, 3) for f in FIELDS},
        "exact_match": round(exact / n, 3),
        "seconds": round(time.perf_counter() - started, 1),
        "errors": errors,
    }


def print_report(name: str, result: dict) -> None:
    acc = result["field_accuracy"]
    print(f"\n== {name} ({result['cases']} cases, {result['seconds']}s)")
    print("  " + "  ".join(f"{f}: {acc[f]:.0%}" for f in FIELDS) + f"  | exact match: {result['exact_match']:.0%}")
    for e in result["errors"]:
        print(f"  #{e['id']:>2} {e['texto']!r}\n      expected {e['esperado']}\n      got      {e['obtenido']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--llm", action="store_true", help="also evaluate the LLM extractor")
    parser.add_argument("--json", type=Path, help="write the results to this file")
    args = parser.parse_args()

    cases = load_cases()
    results = {"rules": score(cases, lambda t: parse_voice_command(t, CATALOG))}
    print_report("Rule-based parser", results["rules"])

    if args.llm:
        from utils.voice_llm import extract_with_llm, llm_model, llm_provider

        provider = llm_provider()
        model = llm_model(provider)

        def predict_llm(text: str) -> dict:
            try:
                return extract_with_llm(text, CATALOG).model_dump()
            except Exception as exc:  # noqa: BLE001 - count failures as wrong answers
                print(f"  ! LLM error on {text!r}: {exc}")
                return {}

        results["llm"] = score(cases, predict_llm)
        results["llm"]["model"] = f"{provider}/{model}"
        print_report(f"LLM extractor ({provider}/{model})", results["llm"])

    if args.json:
        args.json.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
