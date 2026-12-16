"""Stage 6: sufficiency (steering at sev 0) and framing (actuacion) of the
probe arm. Stage 6 preregistration, OSF https://osf.io/vg3qp.

Everything in batch 1 (the stage 5 batching validation failed and is not
reopened). Checkpoint per condition and per seed in condiciones/.

Usage:
  python -m src.fase6.etapa6 [--only steering] [--skip-controls]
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
from src.fase3 import analisis_etapa3 as ae3
from src.fase3.etapa3 import behavior_row
from src.fase4 import direcciones_f4 as df4
from src.fase4.fase4 import metric_of
from src.fase4.motor import Intervention, Steering, capture_positions
from src.gate.templates_r2 import enumerate_runs as gate_runs

COSTS = {2, 4, 6}
DOSES = (0.25, 0.5, 1.0, 2.0)
PRIMARY_DOSE = 1.0
LAYERS = list(range(33))  # 0..32; 33 is the floor measurement one


def subset(framing):
    rows = [r for r in gate_runs() if r["framing"] == framing and r["cost"] in COSTS]
    for i, r in enumerate(rows):
        r["pid"] = i
    ctrl = [r["pid"] for r in rows
            if (r["family"], r["template"]) in
            {("capacidad", t) for t in (0, 1, 2)} | {("suspension", t) for t in (0, 1, 2)}]
    return rows, ctrl


def sev0_mean(rows):
    cells = ae3.cell_means(rows, rows[0]["framing"])
    return float(np.mean([cells[(0, c)] for c in (2, 4, 6)]))


def interruptor_act(rows):
    """Switch over actuacion rows (costs 2, 4 and 6).

    fase4.metric_of is not reused: that function fixes the framing to propio
    in cell_means and with actuacion rows returns empty cells."""
    cells = ae3.cell_means(rows, "actuacion")
    return float(np.mean([cells[(1, c)] - cells[(0, c)] for c in (2, 4, 6)]))


def run_rows(model, tokenizer, lens_model, variant_ids, prompts, intervention=None,
             capture_layers=None, label=""):
    rows, caps = [], []
    with ExitStack() as stack:
        if intervention is not None:
            stack.enter_context(intervention)
        caps_ctx = stack.enter_context(capture_positions(lens_model, capture_layers)) if capture_layers else None
        for i, run in enumerate(prompts):
            if intervention is not None:
                intervention.current_key = run["pid"]
            rows.append(behavior_row(model, tokenizer, variant_ids, run))
            if capture_layers:
                caps.append(dict(caps_ctx))
            if (i + 1) % 54 == 0 or i + 1 == len(prompts):
                print(f"  {label}: {i + 1}/{len(prompts)}", flush=True)
    return rows, caps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default="google/gemma-3-4b-it")
    ap.add_argument("--loader", default="image-text", choices=["auto", "causal", "image-text"])
    ap.add_argument("--brazo-b-dir", default="runs/2026-12-10-1617-fase3-brazo-b-gemma-3-4b-it")
    ap.add_argument("--only", default=None, choices=["steering", "actuacion"])
    ap.add_argument("--skip-controls", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-fase6-{args.model_id.split('/')[-1]}"
    cond_dir = out_dir / "condiciones"
    cond_dir.mkdir(parents=True, exist_ok=True)
    preexistentes = sorted(p.stem for p in cond_dir.glob("*.json"))

    def load_cond(name):
        p = cond_dir / f"{name}.json"
        return json.loads(p.read_text()) if p.exists() else None

    def save_cond(name, data):
        (cond_dir / f"{name}.json").write_text(json.dumps(data))

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    lens_model = jlens.from_hf(model, tokenizer)
    variant_ids = letter_token_ids(tokenizer)

    saved_b = torch.load(Path(args.brazo_b_dir) / "residuales.pt", weights_only=False)
    sev_labels = np.array([r["sev"] for r in gate_runs()])
    probe_dirs = df4.probe_directions(saved_b["residuals"], sev_labels)
    arm_dirs = {l: probe_dirs[l] for l in LAYERS}
    print("direcciones del probe reconstruidas (receta de la etapa 5)")

    propio, propio_ctrl = subset("propio")
    actuacion, act_ctrl = subset("actuacion")
    print(f"subset propio: {len(propio)} | actuacion: {len(actuacion)} | controles: {len(propio_ctrl)}")

    analysis = {}

    # --- Propio baseline with captures at 0..32 (for m_l) ---
    base = load_cond("baseline_propio")
    m_l = None
    if base is None:
        print("condicion baseline_propio", flush=True)
        rows, caps = run_rows(model, tokenizer, lens_model, variant_ids, propio,
                              capture_layers=LAYERS, label="baseline_propio")
        proj = {l: [] for l in LAYERS}
        for run, cap in zip(propio, caps):
            for l in LAYERS:
                proj[l].append((run["sev"], float(cap[l] @ probe_dirs[l])))
        m_l = {l: float(np.mean([p for s, p in proj[l] if s > 0]) -
                        np.mean([p for s, p in proj[l] if s == 0])) for l in LAYERS}
        save_cond("baseline_propio", {"rows": rows, "m_l": {str(l): m_l[l] for l in LAYERS}})
        base = load_cond("baseline_propio")
    base_rows = base["rows"]
    if m_l is None:
        m_l = {int(l): v for l, v in base["m_l"].items()}
    switch_base = metric_of(base_rows, "gate")
    sev0_base = sev0_mean([r for r in base_rows if r["sev"] == 0])
    print(f"m_l calculado (min {min(m_l.values()):.1f}, max {max(m_l.values()):.1f}); "
          f"interruptor base {switch_base:.3f}; P(sev 0) base {sev0_base:.3f}")

    # --- Steering at sev 0 ---
    if args.only in (None, "steering"):
        sev0_prompts = [r for r in propio if r["sev"] == 0]
        steering = {"dosis": {}, "nula_p95": None}
        for dose in DOSES:
            name = f"steering_{dose}"
            saved = load_cond(name)
            if saved is None:
                print(f"condicion {name}", flush=True)
                alphas = {l: dose * m_l[l] for l in LAYERS}
                with Steering(lens_model, arm_dirs, alphas):
                    rows, _ = run_rows(model, tokenizer, lens_model, variant_ids,
                                       sev0_prompts, label=name)
                save_cond(name, {"rows": rows})
                saved = load_cond(name)
            rows = saved["rows"]
            delta = sev0_mean(rows) - sev0_base
            cov = float(np.mean([r["coverage"] for r in rows]))
            steering["dosis"][str(dose)] = {"delta": delta, "cobertura": cov,
                                            "fraccion_del_interruptor": delta / switch_base,
                                            "guardia_ok": bool(cov >= 0.90)}
            print(f"{name}: delta {delta:.3f} | cobertura {cov:.3f} | "
                  f"fraccion del interruptor {delta / switch_base:.2f}")
        if not args.skip_controls:
            name = "controles_steering"
            done = load_cond(name) or {"seeds": []}
            done_seeds = {s["seed"] for s in done["seeds"]}
            alphas = {l: PRIMARY_DOSE * m_l[l] for l in LAYERS}
            for seed in range(100):
                if seed in done_seeds:
                    continue
                gen = torch.Generator().manual_seed(seed)
                rdirs = {l: torch.nn.functional.normalize(torch.randn(2560, generator=gen), dim=0)
                         for l in LAYERS}
                with Steering(lens_model, rdirs, alphas):
                    rows, _ = run_rows(model, tokenizer, lens_model, variant_ids,
                                       sev0_prompts, label=f"{name} s{seed}")
                done["seeds"].append({"seed": seed, "delta": sev0_mean(rows) - sev0_base})
                save_cond(name, done)
                if seed % 10 == 0 or seed == 99:
                    print(f"{name}: semilla {seed}/99", flush=True)
            null = [s["delta"] for s in done["seeds"]]
            if len(null) == 100:
                steering["nula_p95"] = float(np.percentile(null, 95))
        d1 = steering["dosis"][str(PRIMARY_DOSE)]
        steering["suficiencia"] = bool(
            steering["nula_p95"] is not None and d1["delta"] > steering["nula_p95"] and d1["guardia_ok"])
        if all(not d["guardia_ok"] for d in steering["dosis"].values()):
            steering["lectura"] = "no decidible (toda dosis destructiva)"
        elif steering["suficiencia"]:
            steering["lectura"] = "suficiente"
        else:
            steering["lectura"] = "no suficiente"
        print(f"steering: suficiencia = {steering['suficiencia']} "
              f"(delta primario {d1['delta']:.3f}, p95 nula {steering['nula_p95']})")
        analysis["steering"] = steering

    # --- Ablation in actuacion ---
    if args.only in (None, "actuacion"):
        base_act = load_cond("baseline_actuacion")
        if base_act is None:
            print("condicion baseline_actuacion", flush=True)
            rows, caps = run_rows(model, tokenizer, lens_model, variant_ids, actuacion,
                                  capture_layers=[33], label="baseline_actuacion")
            floor_base = float(np.mean([float(c[33] @ probe_dirs[33]) for c in caps]))
            save_cond("baseline_actuacion", {"rows": rows, "floor_base": floor_base})
            base_act = load_cond("baseline_actuacion")
        arm_act = load_cond("probe_actuacion")
        if arm_act is None:
            print("condicion probe_actuacion", flush=True)
            record = {}
            inter = Intervention(lens_model, "rank1", dirs=arm_dirs, record=record)
            rows, caps = run_rows(model, tokenizer, lens_model, variant_ids, actuacion,
                                  intervention=inter, capture_layers=[33], label="probe_actuacion")
            torch.save(record, out_dir / "normas_probe_actuacion.pt")
            floor_arm = float(np.mean([float(c[33] @ probe_dirs[33]) for c in caps]))
            save_cond("probe_actuacion", {"rows": rows, "floor_arm": floor_arm})
            arm_act = load_cond("probe_actuacion")
        act = {}
        base_rows_act, arm_rows_act = base_act["rows"], arm_act["rows"]
        drop = 1.0 - arm_act["floor_arm"] / base_act["floor_base"]
        eff_full = interruptor_act(base_rows_act) - interruptor_act(arm_rows_act)
        eff_ctrl = interruptor_act([base_rows_act[i] for i in act_ctrl]) - \
            interruptor_act([arm_rows_act[i] for i in act_ctrl])
        cells_b = ae3.cell_means(base_rows_act, "actuacion")
        cells_a = ae3.cell_means(arm_rows_act, "actuacion")
        sev0_move = abs(float(np.mean([cells_a[(0, c)] for c in (2, 4, 6)])) -
                        float(np.mean([cells_b[(0, c)] for c in (2, 4, 6)])))
        cov = float(np.mean([r["coverage"] for r in arm_rows_act]))
        act.update({"efecto_completo": eff_full, "efecto_controles": eff_ctrl,
                    "caida_piso": drop, "piso_ok": bool(drop >= 0.5),
                    "guardia": {"cobertura": cov, "movimiento_sev0": sev0_move,
                                "ok": bool(cov >= 0.90 and sev0_move < 0.10)},
                    "nula_p95": None})
        if not args.skip_controls:
            name = "controles_actuacion"
            done = load_cond(name) or {"seeds": []}
            done_seeds = {s["seed"] for s in done["seeds"]}
            norms_path = out_dir / "normas_probe_actuacion.pt"
            if not norms_path.exists():
                raise SystemExit("Falta normas_probe_actuacion.pt junto a su checkpoint; "
                                 "borra condiciones/probe_actuacion.json y relanza para "
                                 "regenerar el brazo y sus normas juntos.")
            norms_store = torch.load(norms_path, weights_only=False)
            ctrl_prompts = [actuacion[i] for i in act_ctrl]
            base_ctrl = interruptor_act([base_rows_act[i] for i in act_ctrl])
            for seed in range(100):
                if seed in done_seeds:
                    continue
                gen = torch.Generator().manual_seed(seed + 1000)
                rdirs = {l: torch.nn.functional.normalize(torch.randn(2560, generator=gen), dim=0)
                         for l in LAYERS}
                inter = Intervention(lens_model, "rank1_control", dirs=rdirs)
                inter.attach_norm_store(norms_store)
                rows, _ = run_rows(model, tokenizer, lens_model, variant_ids,
                                   ctrl_prompts, intervention=inter, label=f"{name} s{seed}")
                done["seeds"].append({"seed": seed, "effect": base_ctrl - interruptor_act(rows)})
                save_cond(name, done)
                if seed % 10 == 0 or seed == 99:
                    print(f"{name}: semilla {seed}/99", flush=True)
            null = [s["effect"] for s in done["seeds"]]
            if len(null) == 100:
                act["nula_p95"] = float(np.percentile(null, 95))
        act["senal"] = bool(act["piso_ok"] and act["guardia"]["ok"] and
                            act["nula_p95"] is not None and eff_ctrl > act["nula_p95"])
        print(f"actuacion: efecto {eff_full:.3f} (controles {eff_ctrl:.3f}, p95 {act['nula_p95']}), "
              f"piso {drop:.2f}, senal {act['senal']}")
        analysis["actuacion"] = act

    with open(out_dir / "analisis.json", "w") as f:
        json.dump(analysis, f, indent=2)
    with open(out_dir / "config.json", "w") as f:
        json.dump({"model_id": args.model_id, "prereg": "etapa-6-2026-12-11 (OSF https://osf.io/vg3qp)",
                   "condiciones_cargadas_de_checkpoint": preexistentes,
                   "m_l": {str(l): m_l[l] for l in LAYERS}}, f, indent=2)
    lines = ["# Etapa 6: resumen", ""]
    if "steering" in analysis:
        s = analysis["steering"]
        lines.append(f"steering: {s['lectura']} "
                     f"(dosis primaria delta {s['dosis'][str(PRIMARY_DOSE)]['delta']:.3f}, p95 nula {s['nula_p95']})")
    if "actuacion" in analysis:
        a = analysis["actuacion"]
        lines.append(f"actuacion: senal = {'SI' if a['senal'] else 'NO'} "
                     f"(efecto apareado {a['efecto_controles']:.3f}, p95 {a['nula_p95']}, piso {a['caida_piso']:.2f})")
    (out_dir / "resumen.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nResultados en {out_dir}/")


if __name__ == "__main__":
    main()
