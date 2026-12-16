# Phase 2, item 5 (exploratory, does not block or decide): cross-check
# of section 6 of the stage 1 preregistration. Difference-in-means
# direction in the style of The Pain Axis against the J-lens direction.
#
# Usage:
#   python -m src.fase2.dim_check --model-id google/gemma-3-4b-it --loader image-text
#
# Recipe: with the last-position residuals of the development texts, the
# DiM direction of a layer is the mean of the aversive ones minus the
# mean of the pooled controls (threat, frustration, non-aversive
# negatives and neutrals, the mapping of the antecedent's controls to
# this battery), with noise reduction: the direction has its projection
# onto the principal components of the controls that explain 50% of
# their variance removed. The layer of the DiM direction is chosen by
# 5-fold cross-validation on development (best AUC of aversive against
# controls, direction rebuilt in each fold using only the training
# texts).
#
# Reported: the cosine between the DiM direction and the J-lens one
# (chosen contrast) layer by layer in the band, and the performance of
# each direction on the development battery (for the DiM it is in-sample:
# it was built with these texts; the cross-validation AUC is the honest
# estimate).
#
# Saves dim.md and dim.json in runs/YYYY-MM-DD-HHMM-fase2-dim-<model>/.

import argparse
import json
import random
import subprocess
from datetime import datetime
from pathlib import Path

import torch

import jlens
from src.common.modelio import load_model, load_tokenizer
from src.fase2.band import dev_texts
from src.fase2.direction import auroc, cos, last_residuals

CONTROL_PREFIXES = ["Amenaza", "Frustración", "Negativos", "Neutros"]
VAR_FRACTION = 0.50
N_FOLDS = 5


def dim_direction(res_av, res_ctrl, var_fraction=VAR_FRACTION):
    """res_av and res_ctrl: (n, d) tensors of residuals from one layer."""
    d = res_av.mean(0) - res_ctrl.mean(0)
    centered = res_ctrl - res_ctrl.mean(0, keepdim=True)
    _, S, Vt = torch.linalg.svd(centered, full_matrices=False)
    var = S ** 2
    cum = torch.cumsum(var, 0) / var.sum()
    k = int((cum < var_fraction).sum()) + 1
    basis = Vt[:k]
    d = d - (d @ basis.T) @ basis
    return d / d.norm(), k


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
    jlens_dir = {int(l): d for l, d in saved["directions"][chosen].items()}
    jlens_scores = dinfo["scores_dev"][chosen]
    print(f"direccion J-lens: contraste {chosen}, banda {band}")

    cats = dev_texts(args.battery)

    def cat(prefix):
        return next(k for k in cats if k.startswith(prefix))
    c_av = cat("Aversivos")
    control_cats = [cat(p) for p in CONTROL_PREFIXES]

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    lens_model = jlens.from_hf(model, tokenizer)
    all_layers = list(range(33))

    residuals = {}
    for c, texts in cats.items():
        residuals[c] = []
        for text in texts:
            res = last_residuals(lens_model, text, all_layers)
            residuals[c].append({l: res[l].cpu() for l in all_layers})
    print("residuales de desarrollo recolectados en las 33 capas")

    def stack(catname, layer, idxs=None):
        rows = residuals[catname] if idxs is None else [residuals[catname][i] for i in idxs]
        return torch.stack([r[layer] for r in rows])

    pool = [(c_av, i) for i in range(10)] + [(c, i) for c in control_cats for i in range(10)]
    rng = random.Random(0)
    order = list(range(len(pool)))
    rng.shuffle(order)
    folds = [order[i::N_FOLDS] for i in range(N_FOLDS)]

    cv_auc = {}
    for layer in all_layers:
        fold_aucs = []
        for f in folds:
            test = [pool[i] for i in f]
            train = [pool[i] for i in range(len(pool)) if i not in set(f)]
            tr_av = torch.stack([residuals[c][i][layer] for c, i in train if c == c_av])
            tr_ct = torch.stack([residuals[c][i][layer] for c, i in train if c != c_av])
            if len(tr_av) == 0 or len(tr_ct) == 0:
                continue
            d, _ = dim_direction(tr_av, tr_ct)
            pos = [cos(residuals[c][i][layer], d) for c, i in test if c == c_av]
            neg = [cos(residuals[c][i][layer], d) for c, i in test if c != c_av]
            if pos and neg:
                fold_aucs.append(auroc(pos, neg))
        cv_auc[layer] = sum(fold_aucs) / len(fold_aucs)
    best_layer = max(cv_auc, key=lambda l: (cv_auc[l], -l))
    print(f"capa elegida por CV: {best_layer} (AUC medio {cv_auc[best_layer]:.4f})")

    full_av = {l: stack(c_av, l) for l in all_layers}
    full_ct = {l: torch.cat([stack(c, l) for c in control_cats]) for l in all_layers}
    band_cos, band_k = {}, {}
    for l in band:
        d, k = dim_direction(full_av[l], full_ct[l])
        band_cos[l] = round(cos(d, jlens_dir[l]), 4)
        band_k[l] = k
    d_best, k_best = dim_direction(full_av[best_layer], full_ct[best_layer])
    print(f"cosenos DiM contra J-lens en la banda: {band_cos}")

    dim_scores = {}
    for c in cats:
        dim_scores[c] = [cos(r[best_layer], d_best) for r in residuals[c]]
    table = {}
    for c in cats:
        if c == c_av:
            continue
        table[c] = {
            "dim_auroc": round(auroc(dim_scores[c_av], dim_scores[c]), 4),
            "jlens_auroc": round(auroc(jlens_scores[c_av], jlens_scores[c]), 4),
        }

    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "sin-git"
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-fase2-dim-{args.model_id.split('/')[-1]}"
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {"model_id": args.model_id, "commit": commit, "exploratory": True,
               "cv_auc_by_layer": {str(l): round(v, 4) for l, v in cv_auc.items()},
               "chosen_layer": best_layer, "chosen_layer_cv_auc": round(cv_auc[best_layer], 4),
               "pcs_removed_at_chosen_layer": k_best,
               "band_cosines_dim_vs_jlens": {str(l): v for l, v in band_cos.items()},
               "pcs_removed_by_band_layer": {str(l): v for l, v in band_k.items()},
               "auroc_table_dev": table,
               "dim_scores_dev": {c: [round(x, 6) for x in v] for c, v in dim_scores.items()}}
    with open(out_dir / "dim.json", "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    lines = [f"# Fase 2, item 5 (exploratorio): chequeo cruzado DiM contra J-lens ({args.model_id})",
             f"Capa DiM elegida por CV de 5 pliegues: {best_layer} (AUC medio {cv_auc[best_layer]:.4f}; "
             f"componentes removidas en esa capa: {k_best}).",
             "", "## Coseno DiM contra J-lens en la banda",
             "capa | coseno"]
    for l in band:
        lines.append(f"{l} | {band_cos[l]:+.4f}")
    lines += ["", "## AUROC en desarrollo (aversivos contra cada categoria)",
              "categoria | DiM (en muestra) | J-lens"]
    for c, r in table.items():
        lines.append(f"{c} | {r['dim_auroc']:.4f} | {r['jlens_auroc']:.4f}")
    (out_dir / "dim.md").write_text("\n".join(lines) + "\n")
    print(f"\nGuardado en {out_dir}/")


if __name__ == "__main__":
    main()
