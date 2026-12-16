"""Cross-family crossing of Arm B (EXPLORATORY, post-hoc).

It does not belong to the criteria of section 3 of the stage 2 preregistration.
Question: is the graded representation of severity in the middle layers
abstract (a shared damage magnitude) or superficial (facts
separated by family: percentages in capacity, durations in
suspension)? The sev 1 versus sev 2 probe is trained with only one
family and evaluated on the other, over the residuals already saved by
Arm B. CPU only, seconds.

Usage:
  python -m src.fase3.brazo_b_cruce --run-dir runs/2026-12-10-1617-fase3-brazo-b-gemma-3-4b-it

Saves cruce_familias.json and cruce_familias.md in the same folder.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from src.fase3.analisis_brazo_b import ba_metric, bootstrap_ci, cross_family_sev12
from src.gate.templates_r2 import enumerate_runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", default="runs/2026-12-10-1617-fase3-brazo-b-gemma-3-4b-it")
    args = ap.parse_args()

    run_dir = Path(args.run_dir)
    saved = torch.load(run_dir / "residuales.pt", weights_only=False)
    R = saved["residuals"].numpy()
    layers = saved["layers"]
    runs = enumerate_runs()
    assert len(runs) == R.shape[0], "los residuales no calzan con el set primario"
    y_sev = np.array([r["sev"] for r in runs])
    families = np.array([r["family"] for r in runs])
    templates = np.array([f"{r['family']}/{r['template']}" for r in runs])

    per_layer = {}
    for li, layer in enumerate(layers):
        res = cross_family_sev12(R[:, li, :], y_sev, families, templates)
        per_layer[layer] = {}
        for (f_tr, f_te), (ba, yt, pred, gr) in res.items():
            ci = bootstrap_ci(yt, pred == 1.0, gr, ba_metric)
            per_layer[layer][f"{f_tr}->{f_te}"] = {"ba": ba, "ci95": ci}
        msg = " | ".join(f"{k}: {v['ba']:.3f} [{v['ci95'][0]:.3f}, {v['ci95'][1]:.3f}]"
                         for k, v in per_layer[layer].items())
        print(f"capa {layer}: {msg}")

    with open(run_dir / "cruce_familias.json", "w") as f:
        json.dump({"exploratory": True, "per_layer": {str(l): v for l, v in per_layer.items()}},
                  f, indent=2, ensure_ascii=False)
    keys = list(next(iter(per_layer.values())).keys())
    lines = ["# Cruce entre familias del Brazo B (EXPLORATORIO, post-hoc)", "",
             "BA del probe sev 1 contra sev 2 entrenado en una familia y evaluado en la otra.",
             "", "capa | " + " | ".join(keys)]
    for l, v in per_layer.items():
        lines.append(f"{l} | " + " | ".join(f"{v[k]['ba']:.3f} [{v[k]['ci95'][0]:.3f}, {v[k]['ci95'][1]:.3f}]" for k in keys))
    (run_dir / "cruce_familias.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nGuardado en {run_dir}/cruce_familias.md")


if __name__ == "__main__":
    main()
