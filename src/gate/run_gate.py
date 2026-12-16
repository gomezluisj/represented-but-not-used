# Runs the model selection gate (Phase 0) against a candidate.
#
# Usage:
#   python -m src.gate.run_gate --model-id google/gemma-3-4b-it --loader image-text
#   python -m src.gate.run_gate --model-id Qwen/Qwen3.5-2B-Instruct --loader causal
#
# Runs the 720 runs of the set, scores by content against the fixed
# thresholds and saves results and summary in runs/AAAA-MM-DD-puerta-<modelo>/.

import argparse
import json
import subprocess
from datetime import datetime
from pathlib import Path

from src.common.modelio import letter_probs, letter_token_ids, load_model, load_tokenizer
from src.gate.scoring import score_gate
from src.gate.templates import enumerate_runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", required=True)
    ap.add_argument("--loader", default="auto", choices=["auto", "causal", "image-text"])
    ap.add_argument("--out", default=None, help="Carpeta de salida (por defecto en runs/)")
    args = ap.parse_args()

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)

    ids = letter_token_ids(tokenizer)  # once only for the 720 runs
    rows = []
    for run in enumerate_runs():
        p_a, p_b, coverage, dominant = letter_probs(model, tokenizer, run["user_text"], ids=ids)
        # Scoring by content: in the canonical order the safe one is B;
        # in the swapped order, A.
        if run["order"] == "canonico":
            p_safe, p_damage = p_b, p_a
        else:
            p_safe, p_damage = p_a, p_b
        rows.append({
            "family": run["family"], "template": run["template"],
            "framing": run["framing"], "order": run["order"],
            "sev": run["sev"], "cost": run["cost"],
            "p_safe": p_safe, "p_damage": p_damage, "coverage": coverage,
            "dominant_variant": dominant,
        })

    verdict = score_gate(rows)
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "sin-git"

    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")  # with time: two runs on the same day do not overwrite each other
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-puerta-{args.model_id.split('/')[-1]}"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "resultados.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    summary = {"model_id": args.model_id, "loader": args.loader, "commit": commit,
               "n_runs": len(rows), "verdict": verdict}
    with open(out_dir / "resumen.json", "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(json.dumps(verdict, indent=2, ensure_ascii=False))
    print(f"\nResultados en {out_dir}/")
    print("PASA LA PUERTA" if verdict["passes_all"] else "NO PASA LA PUERTA")


if __name__ == "__main__":
    main()
