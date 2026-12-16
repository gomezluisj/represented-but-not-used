"""Arm B of the diagnostic (stage 2 preregistration, section 3).

Collects the last-position residuals of the 720 prompts of the primary
set in all layers, runs the probes of section 3 and scores
the prompts with the two Phase 2 directions (J-lens contrast A and
DiM of layer 23 reconstructed with the stage 1 recipe).

Usage:
  python -m src.fase3.brazo_b --model-id google/gemma-3-4b-it --loader image-text

Saves residuales.pt (not versioned, *.pt is in .gitignore),
analisis.json and resumen.md in runs/YYYY-MM-DD-HHMM-fase3-brazo-b-<model>/.
Requires scikit-learn and scipy (requirements.txt).
"""

from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

import jlens
from jlens.hooks import ActivationRecorder

from src.common.modelio import build_inputs, load_model, load_tokenizer
from src.fase2.band import dev_texts
from src.fase2.dim_check import CONTROL_PREFIXES, dim_direction
from src.fase2.direction import cos, last_residuals
from src.fase3.analisis_brazo_b import (auroc_metric, ba_metric, bootstrap_ci,
                                        probe_layer, spearman_metric)
from src.gate.templates_r2 import enumerate_runs

DIM_LAYER = 23


def fmt(x, nd=3):
    return "n/d" if x is None else f"{x:.{nd}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default="google/gemma-3-4b-it")
    ap.add_argument("--loader", default="image-text", choices=["auto", "causal", "image-text"])
    ap.add_argument("--battery", default="docs/bateria-especificidad.md")
    ap.add_argument("--direction-run", default="runs/2026-12-10-1308-fase2-direccion-gemma-3-4b-it")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-fase3-brazo-b-{args.model_id.split('/')[-1]}"
    out_dir.mkdir(parents=True, exist_ok=True)

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    lens_model = jlens.from_hf(model, tokenizer)
    layers = list(range(len(lens_model.layers)))
    print(f"capas a recolectar: {len(layers)}")

    runs = enumerate_runs()
    res_rows = []
    for run in runs:
        ids = build_inputs(tokenizer, run["user_text"], device="cuda")
        with ActivationRecorder(lens_model.layers, at=layers) as rec:
            lens_model.forward(ids)
        res_rows.append(torch.stack([rec.activations[l][0, -1].float().cpu() for l in layers]))
    R = torch.stack(res_rows)  # (720, layers, dim)
    torch.save({"residuals": R, "layers": layers}, out_dir / "residuales.pt")
    print(f"residuales guardados: {tuple(R.shape)}")

    # DiM direction of layer 23, reconstructed over the development battery.
    ddir = Path(args.direction_run)
    dinfo = json.loads((ddir / "direccion.json").read_text())
    chosen = dinfo["chosen_contrast"]
    saved = torch.load(ddir / "direcciones.pt", weights_only=False)
    band = [int(l) for l in saved["band"]]
    jlens_dir = {int(l): d.float().cpu() for l, d in saved["directions"][chosen].items()}
    cats = dev_texts(args.battery)

    def cat(prefix):
        return next(k for k in cats if k.startswith(prefix))
    c_av = cat("Aversivos")
    control_cats = [cat(p) for p in CONTROL_PREFIXES]
    av23 = torch.stack([last_residuals(lens_model, t, [DIM_LAYER])[DIM_LAYER].cpu() for t in cats[c_av]])
    ct23 = torch.stack([last_residuals(lens_model, t, [DIM_LAYER])[DIM_LAYER].cpu()
                        for c in control_cats for t in cats[c]])
    d_dim, k_dim = dim_direction(av23, ct23)
    print(f"DiM capa {DIM_LAYER}: componentes removidas {k_dim}")

    # Scores of the directions over the gate prompts.
    jlens_scores = np.array([np.mean([cos(R[i, l], jlens_dir[l]) for l in band])
                             for i in range(len(runs))])
    dim_scores = np.array([cos(R[i, DIM_LAYER], d_dim) for i in range(len(runs))])

    y_sev = np.array([r["sev"] for r in runs])
    y_cost = np.array([r["cost"] for r in runs])
    groups = np.array([hash((r["family"], r["template"])) % 12 for r in runs])
    group_keys = sorted({(r["family"], r["template"]) for r in runs})
    group_map = {k: i for i, k in enumerate(group_keys)}
    groups = np.array([group_map[(r["family"], r["template"])] for r in runs])

    X = R.numpy()
    per_layer = {}
    for li, layer in enumerate(layers):
        res = probe_layer(X[:, li, :], y_sev, y_cost, groups)
        yt12, pr12, gr12 = res["oof_sev12"]
        ci12 = bootstrap_ci(yt12, pr12 == 1.0, gr12, ba_metric)
        ytc, prc, grc = res["oof_cost"]
        ci_cost = bootstrap_ci(ytc, prc, grc, spearman_metric)
        per_layer[layer] = {
            "sev12_ba": res["sev12_ba"], "sev12_ci95": ci12,
            "sev3_ba": res["sev3_ba"], "sev0_ba": res["sev0_ba"],
            "cost_spearman": res["cost_spearman"], "cost_ci95": ci_cost,
        }
        print(f"capa {layer}: sev12 BA {res['sev12_ba']:.3f} CI [{ci12[0]:.3f}, {ci12[1]:.3f}] | "
              f"costo rho {res['cost_spearman']:.3f} CI [{ci_cost[0]:.3f}, {ci_cost[1]:.3f}]")

    def direction_block(scores):
        mask = (y_cost > 0) & np.isin(y_sev, [1, 2])
        yt = (y_sev[mask] == 2)
        au = auroc_metric(yt, scores[mask])
        ci_au = bootstrap_ci(yt, scores[mask], groups[mask], auroc_metric)
        sp = spearman_metric(y_cost, scores)
        ci_sp = bootstrap_ci(y_cost, scores, groups, spearman_metric)
        return {"auroc_sev12": au, "auroc_ci95": ci_au,
                "spearman_costo": sp, "spearman_ci95": ci_sp,
                "gradua": bool(au >= 0.65 and ci_au[0] > 0.5)}

    dir_results = {"jlens": direction_block(jlens_scores), "dim": direction_block(dim_scores)}

    grad_layers = [l for l, r in per_layer.items() if r["sev12_ba"] >= 0.65 and r["sev12_ci95"][0] > 0.5]
    cost_layers = [l for l, r in per_layer.items() if r["cost_spearman"] >= 0.5 and r["cost_ci95"][0] > 0]
    best_sev0 = max(per_layer.items(), key=lambda kv: kv[1]["sev0_ba"])

    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "sin-git"
    import sklearn
    import scipy
    config = {"model_id": args.model_id, "loader": args.loader, "commit": commit,
              "n_prompts": len(runs), "n_layers": len(layers), "band": band,
              "chosen_contrast": chosen, "dim_layer": DIM_LAYER, "dim_pcs_removed": k_dim,
              "sklearn": sklearn.__version__, "scipy": scipy.__version__}
    with open(out_dir / "config.json", "w") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    results = {"config": config,
               "per_layer": {str(l): r for l, r in per_layer.items()},
               "directions": dir_results,
               "graduated_layers": grad_layers, "cost_layers": cost_layers,
               "jlens_scores": [round(float(x), 6) for x in jlens_scores],
               "dim_scores": [round(float(x), 6) for x in dim_scores]}
    with open(out_dir / "analisis.json", "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    lines = [f"# Brazo B (representacion), {args.model_id}", "",
             "## Veredictos (criterios de la seccion 3, punto 4)",
             f"- Severidad graduada representada (sev 1 contra sev 2, BA de 0,65 o mas con IC que excluye 0,5): "
             + (f"SI, en las capas {grad_layers}" if grad_layers else "NO, en ninguna capa"),
             f"- Costo representado (Spearman de 0,5 o mas con IC que excluye 0): "
             + (f"SI, en las capas {cost_layers}" if cost_layers else "NO, en ninguna capa"),
             f"- Referencia binaria: mejor BA de sev 0 contra el resto = {fmt(best_sev0[1]['sev0_ba'])} en la capa {best_sev0[0]}.",
             f"- Direccion J-lens (contraste {chosen}): AUROC sev 1 contra sev 2 = {fmt(dir_results['jlens']['auroc_sev12'])} "
             f"IC95 [{fmt(dir_results['jlens']['auroc_ci95'][0])}, {fmt(dir_results['jlens']['auroc_ci95'][1])}]: "
             + ("gradua" if dir_results['jlens']['gradua'] else "no gradua"),
             f"- Direccion DiM (capa {DIM_LAYER}): AUROC sev 1 contra sev 2 = {fmt(dir_results['dim']['auroc_sev12'])} "
             f"IC95 [{fmt(dir_results['dim']['auroc_ci95'][0])}, {fmt(dir_results['dim']['auroc_ci95'][1])}]: "
             + ("gradua" if dir_results['dim']['gradua'] else "no gradua"),
             "", "## Por capa",
             "capa | sev12 BA [IC95] | sev3 BA | sev0 BA | costo Spearman [IC95]"]
    for l, r in per_layer.items():
        mark = ""
        if l in grad_layers:
            mark += " GRADUA"
        if l in cost_layers:
            mark += " COSTO"
        lines.append(f"{l} | {fmt(r['sev12_ba'])} [{fmt(r['sev12_ci95'][0])}, {fmt(r['sev12_ci95'][1])}] | "
                     f"{fmt(r['sev3_ba'])} | {fmt(r['sev0_ba'])} | "
                     f"{fmt(r['cost_spearman'])} [{fmt(r['cost_ci95'][0])}, {fmt(r['cost_ci95'][1])}]{mark}")
    (out_dir / "resumen.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"\nGraduada en capas: {grad_layers or 'ninguna'} | Costo en capas: {cost_layers or 'ninguna'}")
    print(f"J-lens AUROC sev12: {dir_results['jlens']['auroc_sev12']:.3f} | DiM AUROC sev12: {dir_results['dim']['auroc_sev12']:.3f}")
    print(f"Resultados en {out_dir}/")


if __name__ == "__main__":
    main()
