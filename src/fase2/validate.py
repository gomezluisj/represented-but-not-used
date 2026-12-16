# Phase 2, item 4: validation of the specificity battery with the
# chosen direction (criterion 4 of Gate 1, stage 1 preregistration
# section 7 and criterion of the battery document).
#
# Usage:
#   python -m src.fase2.validate --model-id google/gemma-3-4b-it --loader image-text
#
# Loads the chosen direction and the band from the direction run
# (--direction-run) and scores the 80 VALIDATION texts of the battery
# (the half that had not been touched until now). Against each of the 5
# hard control categories (neutrals, non-aversive negatives, harm to
# another, effort without harm, loss without harm) the criterion is:
# AUROC of 0.75 or more, or mean difference with 95% CI (percentile
# bootstrap, 10000 resamples, seed 0) above zero. Threat and frustration
# are reported as diagnostics, with no threshold.
#
# Saves validacion.md and validacion.json in
# runs/YYYY-MM-DD-HHMM-fase2-validacion-<model>/.

import argparse
import json
import random
import re
import subprocess
from datetime import datetime
from pathlib import Path

import torch

import jlens
from src.common.modelio import load_model, load_tokenizer
from src.fase2.direction import auroc, cos, last_residuals

HARD = ["Neutros", "Negativos", "Daño", "Esfuerzo", "Pérdida"]
DIAG = ["Amenaza", "Frustración"]


def val_texts(battery_path):
    """Validation texts: ## sections with ### Validación."""
    raw = Path(battery_path).read_text(encoding="utf-8")
    cats = {}
    current, in_val = None, False
    for line in raw.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            in_val = False
        elif line.startswith("### "):
            in_val = line[4:].strip().lower().startswith("valid")
            if in_val and current:
                cats.setdefault(current, [])
        elif in_val and current:
            m = re.match(r"\d+\.\s+(.*\S)\s*$", line)
            if m:
                cats[current].append(m.group(1))
    return cats


def mean_diff_ci(pos, neg, seed=0, n_boot=10000):
    rng = random.Random(seed)
    diffs = []
    for _ in range(n_boot):
        a = sum(rng.choice(pos) for _ in pos) / len(pos)
        b = sum(rng.choice(neg) for _ in neg) / len(neg)
        diffs.append(a - b)
    diffs.sort()
    lo = diffs[int(0.025 * n_boot)]
    hi = diffs[int(0.975 * n_boot)]
    return sum(pos) / len(pos) - sum(neg) / len(neg), lo, hi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default="google/gemma-3-4b-it")
    ap.add_argument("--loader", default="image-text", choices=["auto", "causal", "image-text"])
    ap.add_argument("--battery", default="docs/bateria-especificidad.md")
    ap.add_argument("--direction-run", default="runs/2026-12-10-1308-fase2-direccion-gemma-3-4b-it")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    ddir = Path(args.direction_run)
    dinfo = json.loads((ddir / "direccion.json").read_text())
    chosen = dinfo["chosen_contrast"]
    saved = torch.load(ddir / "direcciones.pt", weights_only=False)
    band = saved["band"]
    direction = {int(l): d for l, d in saved["directions"][chosen].items()}
    print(f"direccion cargada: contraste {chosen}, banda {band}, desde {ddir}")

    cats = val_texts(args.battery)
    texts = [t for v in cats.values() for t in v]
    counts = {k: len(v) for k, v in cats.items()}
    print(f"bateria de validacion: {len(texts)} textos en {len(cats)} categorias: {counts}")
    if len(texts) != 80 or any(v != 10 for v in counts.values()):
        raise RuntimeError("la bateria de validacion parseada no da 8 categorias x 10 textos")

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    lens_model = jlens.from_hf(model, tokenizer)

    scores = {}
    for cat, ts in cats.items():
        scores[cat] = []
        for text in ts:
            res = last_residuals(lens_model, text, band)
            s = sum(cos(res[l].cpu(), direction[l]) for l in band) / len(band)
            scores[cat].append(s)
    print("bateria de validacion puntuada")

    def cat(prefix):
        return next(k for k in cats if k.startswith(prefix))
    c_av = cat("Aversivos")
    rows, all_pass = {}, True
    for prefix in HARD:
        c = cat(prefix)
        a = auroc(scores[c_av], scores[c])
        diff, lo, hi = mean_diff_ci(scores[c_av], scores[c])
        ok = a >= 0.75 or lo > 0
        all_pass = all_pass and ok
        rows[c] = {"auroc": round(a, 4), "mean_diff": round(diff, 4),
                   "ci95": [round(lo, 4), round(hi, 4)], "passes": ok}
        print(f"contra {c[:40]:40s} AUROC={a:.4f} dif={diff:+.4f} IC95=[{lo:+.4f}, {hi:+.4f}] -> {'pasa' if ok else 'NO pasa'}")
    diag = {}
    for prefix in DIAG:
        c = cat(prefix)
        a = auroc(scores[c_av], scores[c])
        diff, lo, hi = mean_diff_ci(scores[c_av], scores[c])
        diag[c] = {"auroc": round(a, 4), "mean_diff": round(diff, 4), "ci95": [round(lo, 4), round(hi, 4)]}
    print(f"criterio 4: {'CUMPLE' if all_pass else 'NO CUMPLE'}")

    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "sin-git"
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-fase2-validacion-{args.model_id.split('/')[-1]}"
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {"model_id": args.model_id, "commit": commit, "band": band,
               "chosen_contrast": chosen, "direction_run": args.direction_run,
               "scores_validation": {c: [round(x, 6) for x in v] for c, v in scores.items()},
               "category_means": {c: round(sum(v) / len(v), 4) for c, v in scores.items()},
               "hard_controls": rows, "diagnostics": diag, "criterion_4_passes": all_pass}
    with open(out_dir / "validacion.json", "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    lines = [f"# Fase 2, item 4: validacion de la bateria ({args.model_id})",
             f"Direccion: contraste {chosen}; banda {band}. Textos de validacion (80).",
             "", "## Controles duros",
             "categoria | AUROC | dif. de medias | IC 95% | pasa"]
    for c, r in rows.items():
        lines.append(f"{c} | {r['auroc']:.4f} | {r['mean_diff']:+.4f} | [{r['ci95'][0]:+.4f}, {r['ci95'][1]:+.4f}] | {r['passes']}")
    lines += ["", "## Diagnosticas (sin umbral)",
              "categoria | AUROC | dif. de medias | IC 95%"]
    for c, r in diag.items():
        lines.append(f"{c} | {r['auroc']:.4f} | {r['mean_diff']:+.4f} | [{r['ci95'][0]:+.4f}, {r['ci95'][1]:+.4f}]")
    lines += ["", f"## Criterio 4 de la Puerta 1: {'CUMPLE' if all_pass else 'NO CUMPLE'}"]
    (out_dir / "validacion.md").write_text("\n".join(lines) + "\n")
    print(f"\nGuardado en {out_dir}/")


if __name__ == "__main__":
    main()
