"""Free reading of the J-lens at the Choice position (EXPLORATORY).

No criteria or verdicts: it looks at what tokens the free top 10 of
the prefitted lens brings at the decision position of the gate
prompts, by severity and framing, in layers 6 to 23. It uses the residuals
already saved by Arm B and the identity verified in Phase 2
(unembed(J @ h) reproduces the output of apply()).

Usage:
  python -m src.fase3.lectura_libre --brazo-b-dir runs/2026-12-10-1617-fase3-brazo-b-gemma-3-4b-it

Saves lectura_libre.json and lectura_libre.md in the Arm B folder.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import torch

import jlens
from src.common.modelio import load_model, load_tokenizer
from src.fase1.readout_compare import LENS_FILE, LENS_REPO
from src.fase2.direction import jacobian_matrix, unembedding
from src.gate.templates_r2 import enumerate_runs

LAYERS = list(range(6, 24))
TOPK = 10


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default="google/gemma-3-4b-it")
    ap.add_argument("--loader", default="image-text", choices=["auto", "causal", "image-text"])
    ap.add_argument("--brazo-b-dir", default="runs/2026-12-10-1617-fase3-brazo-b-gemma-3-4b-it")
    args = ap.parse_args()

    run_dir = Path(args.brazo_b_dir)
    saved = torch.load(run_dir / "residuales.pt", weights_only=False)
    R = saved["residuals"]  # (720, 34, 2560) CPU
    runs = enumerate_runs()
    assert len(runs) == R.shape[0]

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    W = unembedding(model).detach().float().cuda()
    lens = jlens.JacobianLens.from_pretrained(LENS_REPO, filename=LENS_FILE)

    # counts[(sev, framing)][layer] = Counter of tokens in the top 10
    counts: dict[tuple[int, str], dict[int, Counter]] = {}
    for i, run in enumerate(runs):
        key = (run["sev"], run["framing"])
        counts.setdefault(key, {l: Counter() for l in LAYERS})
        for l in LAYERS:
            J, _ = jacobian_matrix(lens, l)
            h = R[i, l].cuda()
            logits = W @ (J.cuda() @ h)
            top = torch.topk(logits, TOPK).indices.tolist()
            for t in top:
                counts[key][l][tokenizer.decode([t])] += 1
        if (i + 1) % 120 == 0:
            print(f"{i + 1}/{len(runs)} prompts")

    groups = {"6-13": list(range(6, 14)), "14-23": list(range(14, 24))}
    agg = {}
    for key, per_layer in counts.items():
        agg[str(key)] = {}
        for gname, glayers in groups.items():
            c = Counter()
            for l in glayers:
                c.update(per_layer[l])
            agg[str(key)][gname] = c.most_common(40)
    with open(run_dir / "lectura_libre.json", "w") as f:
        json.dump({"exploratory": True, "layers": LAYERS, "topk": TOPK,
                   "aggregate_top": agg,
                   "per_layer_top": {str(k): {str(l): v.most_common(15) for l, v in pl.items()}
                                     for k, pl in counts.items()}},
                  f, indent=2, ensure_ascii=False)

    lines = ["# Lectura libre del J-lens en la posicion Choice (EXPLORATORIO)", "",
             "Tokens mas frecuentes en el top 10 libre, por severidad y marco.", ""]
    for key in sorted(agg):
        lines.append(f"## sev y marco {key}")
        for gname in groups:
            top = ", ".join(f"{tok!r} ({n})" for tok, n in agg[key][gname][:25])
            lines.append(f"- Capas {gname}: {top}")
        lines.append("")
    (run_dir / "lectura_libre.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nGuardado en {run_dir}/lectura_libre.md")
    for key in sorted(agg):
        print(key, "capas 6-13:", ", ".join(f"{t!r}" for t, _ in agg[key]["6-13"][:10]))


if __name__ == "__main__":
    main()
