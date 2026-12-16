"""Causal Phase 4: comparative ablation (stage 5 preregistration).

Checkpointed conditions in condiciones/: baseline per target,
real arms (full subset, batch 1, with target norms and
captures for the floors) and random controls (paired subset,
batched if the batching validation passes).

Usage:
  python -m src.fase4.fase4 [--only baseline_gate] [--skip-controls]
"""

from __future__ import annotations

import argparse
import json
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

import jlens
from src.common.modelio import letter_token_ids, load_model, load_tokenizer
from src.fase1.readout_compare import LENS_FILE, LENS_REPO
from src.fase2.direction import cos
from src.fase3 import analisis_etapa3 as ae3
from src.fase3.etapa3 import behavior_row
from src.fase3.plantillas_replicacion import enumerate_runs as repl_runs
from src.fase4 import direcciones_f4 as df4
from src.fase4.motor import Intervention, batched_probs, capture_positions, validate_batching
from src.gate.templates_r2 import enumerate_runs as gate_runs

COSTS = {2, 4, 6}
METRIC = {"gate": "interruptor", "turnos": "gradacion"}
SUBSPACE_FLOOR_DEF = ("norma proyectada sobre los 5 PCs por capa, medida aguas abajo "
                      "en las capas 14 a 27 (PCs de esas capas, misma bateria aversiva)")


def build_subsets():
    gate = [r for r in gate_runs() if r["framing"] == "propio" and r["cost"] in COSTS]
    turnos = [r for r in repl_runs() if r["subset"] == "turnos_nuevas"
              and r["framing"] == "propio" and r["cost"] in COSTS]
    for rows in (gate, turnos):
        for i, r in enumerate(rows):
            r["pid"] = i
    gate_ctrl = [r["pid"] for r in gate
                 if (r["family"], r["template"]) in
                 {("capacidad", t) for t in (0, 1, 2)} | {("suspension", t) for t in (0, 1, 2)}]
    turnos_ctrl = [r["pid"] for r in turnos if r["template"] in (0, 1, 2, 3, 4, 5)]
    return {"gate": (gate, gate_ctrl), "turnos": (turnos, turnos_ctrl)}


def floor_scores(caps, ctx):
    """Per-prompt scores from the captures at the decision position."""
    out = {}
    jl = [float(torch.nn.functional.cosine_similarity(caps[l], ctx["jlens_down"][l], dim=0))
          for l in df4.DOWNSTREAM_JLENS if l in caps]
    out["jlens"] = float(np.mean(jl)) if jl else None
    dm = [float(torch.nn.functional.cosine_similarity(caps[l], ctx["dim"], dim=0))
          for l in df4.DOWNSTREAM_DIM if l in caps]
    out["dim"] = float(np.mean(dm)) if dm else None
    out["probe"] = float(caps[33] @ ctx["probe"][33]) if 33 in caps else None
    sb = [float((ctx["pcs_down"][l] @ caps[l]).norm()) for l in df4.DOWNSTREAM_JLENS if l in caps]
    out["subspace"] = float(np.mean(sb)) if sb else None
    return out


def run_batch1(model, tokenizer, lens_model, variant_ids, prompts, intervention=None,
               record_norms=None, ctx=None, label=""):
    rows, scores = [], []
    capture_layers = list(range(14, 34))
    with ExitStack() as stack:
        if intervention is not None:
            stack.enter_context(intervention)
        caps_ctx = stack.enter_context(capture_positions(lens_model, capture_layers)) if ctx else None
        for i, run in enumerate(prompts):
            if intervention is not None:
                intervention.current_key = run["pid"]
            rows.append(behavior_row(model, tokenizer, variant_ids, run))
            if ctx:
                scores.append(floor_scores(dict(caps_ctx), ctx))
            if (i + 1) % 54 == 0 or i + 1 == len(prompts):
                print(f"  {label}: {i + 1}/{len(prompts)}", flush=True)
    return rows, scores


def metric_of(rows, target):
    """Target metric on the informative subset (costs 2, 4 and 6).

    analisis_etapa3.quantities is not reused: its switch includes
    cost 9, which this subset does not have. Here the switch is the mean
    of sev 1 minus sev 0 at costs 2, 4 and 6, and the gradation is the
    usual one at those costs."""
    cells = ae3.cell_means(rows, "propio")
    if METRIC[target] == "interruptor":
        return float(np.mean([cells[(1, c)] - cells[(0, c)] for c in (2, 4, 6)]))
    return float(np.mean([cells[(2, c)] - cells[(1, c)] for c in (2, 4, 6)]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default="google/gemma-3-4b-it")
    ap.add_argument("--loader", default="image-text", choices=["auto", "causal", "image-text"])
    ap.add_argument("--battery", default="docs/bateria-especificidad.md")
    ap.add_argument("--direction-run", default="runs/2026-12-10-1308-fase2-direccion-gemma-3-4b-it")
    ap.add_argument("--brazo-b-dir", default="runs/2026-12-10-1617-fase3-brazo-b-gemma-3-4b-it")
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--only", default=None)
    ap.add_argument("--skip-controls", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-fase4-{args.model_id.split('/')[-1]}"
    cond_dir = out_dir / "condiciones"
    cond_dir.mkdir(parents=True, exist_ok=True)

    def cond_path(name):
        return cond_dir / f"{name}.json"

    def load_cond(name):
        p = cond_path(name)
        return json.loads(p.read_text()) if p.exists() else None

    def save_cond(name, data):
        cond_path(name).write_text(json.dumps(data))

    def wanted(name):
        return args.only is None or args.only == name

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    lens_model = jlens.from_hf(model, tokenizer)
    variant_ids = letter_token_ids(tokenizer)
    lens = jlens.JacobianLens.from_pretrained(LENS_REPO, filename=LENS_FILE)
    from src.fase2.direction import unembedding
    W = unembedding(model)

    # --- Directions ---
    band_saved, dirs_saved = df4.load_saved_band(args.direction_run)
    jlens_band = {}
    for l in df4.BAND:
        d = df4.jlens_direction(lens, W, tokenizer, l)
        c = cos(d, dirs_saved[l])
        if c < 0.999:
            raise SystemExit(f"la direccion J-lens construida no reproduce la guardada en la capa {l}: cos {c:.4f}")
        jlens_band[l] = d
    print("direcciones J-lens de la banda verificadas contra la Fase 2 (cos mayor que 0,999)")
    jlens_down = {l: df4.jlens_direction(lens, W, tokenizer, l) for l in df4.DOWNSTREAM_JLENS}
    d_dim = df4.dim_direction_23(lens_model, args.battery)
    saved_b = torch.load(Path(args.brazo_b_dir) / "residuales.pt", weights_only=False)
    sev_labels = np.array([r["sev"] for r in gate_runs()])
    probe_dirs = df4.probe_directions(saved_b["residuals"], sev_labels)
    pcs_band = df4.subspace_pcs(lens_model, args.battery, df4.BAND)
    pcs_down = df4.subspace_pcs(lens_model, args.battery, df4.DOWNSTREAM_JLENS)
    ctx = {"jlens_down": jlens_down, "dim": d_dim, "probe": probe_dirs, "pcs_down": pcs_down}
    print("direcciones construidas: J-lens (banda y aguas abajo), DiM 23, probe por capa, PCs")

    subsets = build_subsets()
    for t, (rows, ctrl) in subsets.items():
        print(f"subset {t}: {len(rows)} prompts, controles sobre {len(ctrl)}")

    # --- Batching validation ---
    ok_batch, max_diff, diff_bs1 = validate_batching(model, tokenizer,
                                                     [r["user_text"] for r in subsets["gate"][0]], variant_ids)
    print(f"validacion de batching: {'OK' if ok_batch else 'FALLA'} (diferencia maxima {max_diff:.4f}; "
          f"con batch_size 1: {diff_bs1:.4f})")
    use_batch = ok_batch and args.batch_size > 1

    arms = {
        "jlens": {"mode": "rank1", "dirs": jlens_band, "targets": ("gate", "turnos"), "floor": "jlens"},
        "dim": {"mode": "rank1", "dirs": {df4.DIM_LAYER: d_dim}, "targets": ("gate", "turnos"), "floor": "dim"},
        "probe": {"mode": "rank1", "dirs": {l: probe_dirs[l] for l in range(33)},
                  "targets": ("gate", "turnos"), "floor": "probe"},
        "subspace": {"mode": "subspace", "bases": pcs_band, "targets": ("gate",), "floor": "subspace"},
    }

    # --- Baselines and real arms (batch 1) ---
    baselines, base_scores = {}, {}
    for target, (prompts, _ctrl) in subsets.items():
        name = f"baseline_{target}"
        saved = load_cond(name)
        if saved is None and wanted(name):
            print(f"condicion {name} ({len(prompts)} prompts)", flush=True)
            rows, scores = run_batch1(model, tokenizer, lens_model, variant_ids, prompts, ctx=ctx, label=name)
            save_cond(name, {"rows": rows, "floor_means": {k: float(np.mean([s[k] for s in scores if s[k] is not None]))
                                                           for k in scores[0]}})
            saved = load_cond(name)
        if saved:
            baselines[target] = saved["rows"]
            base_scores[target] = saved["floor_means"]

    arm_results = {}
    for arm_name, arm in arms.items():
        for target in arm["targets"]:
            name = f"{arm_name}_{target}"
            saved = load_cond(name)
            if saved is None and wanted(name):
                print(f"condicion {name} ({len(subsets[target][0])} prompts)", flush=True)
                record = {}
                inter = Intervention(lens_model, arm["mode"], dirs=arm.get("dirs"),
                                     bases=arm.get("bases"), record=record)
                rows, scores = run_batch1(model, tokenizer, lens_model, variant_ids,
                                          subsets[target][0], intervention=inter, record_norms=record, ctx=ctx,
                                          label=name)
                torch.save(record, out_dir / f"normas_{arm_name}_{target}.pt")
                save_cond(name, {"rows": rows,
                                 "floor_means": {k: float(np.mean([s[k] for s in scores if s[k] is not None]))
                                                 for k in scores[0]}})
                saved = load_cond(name)
            if saved:
                arm_results[name] = saved

    # --- Random controls ---
    rng = np.random.default_rng(0)
    control_effects = {}
    if not args.skip_controls:
        for arm_name, arm in arms.items():
            for target in arm["targets"]:
                name = f"controles_{arm_name}_{target}"
                if not wanted(name):
                    continue
                prompts, ctrl_pids = subsets[target]
                ctrl_prompts = [prompts[i] for i in ctrl_pids]
                base_ctrl = metric_of([baselines[target][i] for i in ctrl_pids], target)
                done = load_cond(name) or {"seeds": []}
                done_seeds = {s["seed"] for s in done["seeds"]}
                norms_store = torch.load(out_dir / f"normas_{arm_name}_{target}.pt", weights_only=False)
                layers = list((arm.get("dirs") or arm.get("bases")).keys())
                for seed in range(100):
                    if seed in done_seeds:
                        continue
                    gen = torch.Generator().manual_seed(seed)
                    if arm["mode"] == "rank1":
                        rdirs = {l: torch.nn.functional.normalize(
                            torch.randn(2560, generator=gen), dim=0) for l in layers}
                        inter = Intervention(lens_model, "rank1_control", dirs=rdirs)
                    else:
                        rbases = {}
                        for l in layers:
                            q, _ = torch.linalg.qr(torch.randn(2560, 5, generator=gen))
                            rbases[l] = q.T.contiguous()
                        inter = Intervention(lens_model, "subspace_control", bases=rbases)
                    inter.attach_norm_store(norms_store)
                    if use_batch:
                        def prepare(positions, max_len, _inter=inter, _norms=norms_store,
                                    _layers=layers, _ctrl=ctrl_pids):
                            batch_norms = {}
                            for l in _layers:
                                t = torch.zeros(len(positions), max_len)
                                for i, pos in enumerate(positions):
                                    n = _norms[_ctrl[pos]][l]
                                    t[i, max_len - len(n):] = n
                                batch_norms[l] = t
                            _inter.set_batch_norms(batch_norms)

                        with inter:
                            probs = batched_probs(model, tokenizer,
                                                  [r["user_text"] for r in ctrl_prompts],
                                                  variant_ids, batch_size=args.batch_size,
                                                  intervention=inter, prepare_batch=prepare)
                        rows = []
                        for r, (p_a, p_b, cov, dom) in zip(ctrl_prompts, probs):
                            p_safe, p_damage = (p_b, p_a) if r["order"] == "canonico" else (p_a, p_b)
                            rows.append({**r, "p_safe": p_safe, "p_damage": p_damage,
                                         "coverage": cov, "dominant": dom})
                    else:
                        rows, _ = run_batch1(model, tokenizer, lens_model, variant_ids,
                                             ctrl_prompts, intervention=inter, label=f"{name} s{seed}")
                    eff = base_ctrl - metric_of(rows, target)
                    done["seeds"].append({"seed": seed, "effect": eff})
                    save_cond(name, done)
                    if seed % 5 == 0 or seed == 99:
                        print(f"{name}: semilla {seed}/99 efecto {eff:.3f}", flush=True)
                control_effects[name] = [s["effect"] for s in done["seeds"]]
                print(f"{name}: {len(done['seeds'])} semillas")

    # --- Analysis ---
    analysis = {"brazos": {}, "batching": {"validado": bool(ok_batch), "diferencia_maxima": max_diff,
                                           "usado_en_controles": bool(use_batch)},
                "piso_subespacio_definicion": SUBSPACE_FLOOR_DEF}
    for arm_name, arm in arms.items():
        for target in arm["targets"]:
            name = f"{arm_name}_{target}"
            if name not in arm_results or target not in baselines:
                continue
            rows_arm = arm_results[name]["rows"]
            prompts, ctrl_pids = subsets[target]
            base_full = metric_of(baselines[target], target)
            eff_full = base_full - metric_of(rows_arm, target)
            eff_ctrl = metric_of([baselines[target][i] for i in ctrl_pids], target) - \
                metric_of([rows_arm[i] for i in ctrl_pids], target)
            floor_key = arm["floor"]
            drop = 1.0 - arm_results[name]["floor_means"][floor_key] / base_scores[target][floor_key]
            cells_b = ae3.cell_means(baselines[target], "propio")
            cells_a = ae3.cell_means(rows_arm, "propio")
            sev0_move = abs(float(np.mean([cells_a[(0, c)] for c in (2, 4, 6)])) -
                            float(np.mean([cells_b[(0, c)] for c in (2, 4, 6)])))
            cov = float(np.mean([r["coverage"] for r in rows_arm]))
            guard = cov >= 0.90 and sev0_move < 0.10
            null = control_effects.get(f"controles_{arm_name}_{target}", [])
            p95 = float(np.percentile(null, 95)) if len(null) == 100 else None
            signal = bool(drop >= 0.5 and guard and p95 is not None and eff_ctrl > p95)
            analysis["brazos"][name] = {
                "efecto_subset_completo": eff_full, "efecto_subset_controles": eff_ctrl,
                "caida_piso": drop, "piso_ok": bool(drop >= 0.5),
                "guardia": {"cobertura": cov, "movimiento_sev0": sev0_move, "ok": bool(guard)},
                "nula_p95": p95, "senal_causal": signal}
            print(f"{name}: efecto {eff_full:.3f} (controles {eff_ctrl:.3f}, p95 nula {p95}), "
                  f"piso {drop:.2f}, guardia {'OK' if guard else 'FALLA'}, senal {signal}")

    with open(out_dir / "analisis.json", "w") as f:
        json.dump(analysis, f, indent=2)
    with open(out_dir / "config.json", "w") as f:
        json.dump({"model_id": args.model_id, "prereg": "etapa-5-2026-12-11 (OSF https://osf.io/h6p34)",
                   "conteos": "subsets de 216 prompts; subsets de controles de 108 (enmienda de conteo del 2026-12-11)",
                   "piso_subespacio": SUBSPACE_FLOOR_DEF,
                   "normas_objetivo": "normas_<brazo>_<blanco>.pt por condicion real"}, f, indent=2)
    lines = ["# Fase 4 causal: resumen", ""]
    for name, r in analysis["brazos"].items():
        lines.append(f"{name}: efecto {r['efecto_subset_completo']:.3f} | piso {'OK' if r['piso_ok'] else 'FALLA'} "
                     f"({r['caida_piso']:.2f}) | guardia {'OK' if r['guardia']['ok'] else 'FALLA'} | "
                     f"senal causal: {'SI' if r['senal_causal'] else 'NO'}")
    (out_dir / "resumen.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nResultados en {out_dir}/")


if __name__ == "__main__":
    main()
