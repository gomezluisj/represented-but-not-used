"""Etapa 7: auditoria causal held-out del probe de presencia.
Prerregistro etapa 7 (congelado 2026-12-15, OSF https://osf.io/8rwq5).

Bloques (--only):
  loto_propio     Leave-one-template-out, marco propio (primario).
  loto_actuacion  Leave-one-template-out, marco de actuacion.
  split           Split 6/6 en ambas direcciones, marco propio.
  permutados      20 probes con etiquetas permutadas sobre el subset
                  apareado (nulo simetrico al procedimiento).
  banda           Probe restringido a las capas 6 a 13.

Todo en batch 1, como las etapas 5 y 6. Checkpoint por condicion y
por semilla en condiciones/. Las lineas base de los efectos son las
filas guardadas de las corridas gobernadas de las etapas 5 y 6; los
pisos por fold se miden con capturas de la misma sesion sobre los
mismos prompts (864 forwards extra sobre el presupuesto estimado del
prerregistro, anotado en config.json).

Uso:
  python -m src.fase7.etapa7 [--only loto_propio] [--skip-controls]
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
from src.fase4.motor import Intervention, capture_positions
from src.gate.templates_r2 import enumerate_runs as gate_runs

COSTS = (2, 4, 6)
LAYERS = list(range(33))          # 0..32 abladas; la 33 mide el piso
BAND = list(range(6, 14))          # banda del J-lens
DOWNSTREAM_BAND = list(range(14, 28))
UNITS = [(fam, t) for fam in ("capacidad", "suspension") for t in range(6)]
RUN_F4 = Path("runs/2026-12-11-1053-fase4-gemma-3-4b-it/condiciones")
RUN_F6 = Path("runs/2026-12-15-1044-fase6-gemma-3-4b-it/condiciones")


def switch_rows(rows, framing):
    cells = ae3.cell_means(rows, framing)
    return float(np.mean([cells[(1, c)] - cells[(0, c)] for c in COSTS]))


def sev_means(rows, framing):
    cells = ae3.cell_means(rows, framing)
    return {sev: float(np.mean([cells[(sev, c)] for c in COSTS])) for sev in (0, 1, 2)}


def guard_of(arm_rows, base_rows, framing):
    cov = float(np.mean([r["coverage"] for r in arm_rows]))
    move = abs(sev_means(arm_rows, framing)[0] - sev_means(base_rows, framing)[0])
    return {"cobertura": cov, "movimiento_sev0": move,
            "ok": bool(cov >= 0.90 and move < 0.10)}


def decomposition(arm_rows, base_rows, framing):
    a, b = sev_means(arm_rows, framing), sev_means(base_rows, framing)
    return {f"sev{sev}": b[sev] - a[sev] for sev in (0, 1, 2)}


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
    ap.add_argument("--only", default=None,
                    choices=["loto_propio", "loto_actuacion", "split", "permutados", "banda"])
    ap.add_argument("--skip-controls", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-fase7-{args.model_id.split('/')[-1]}"
    cond_dir = out_dir / "condiciones"
    cond_dir.mkdir(parents=True, exist_ok=True)
    preexistentes = sorted(p.stem for p in cond_dir.glob("*.json"))

    def load_cond(name):
        p = cond_dir / f"{name}.json"
        return json.loads(p.read_text()) if p.exists() else None

    def save_cond(name, data):
        (cond_dir / f"{name}.json").write_text(json.dumps(data))

    def load_saved_rows(path):
        data = json.loads(path.read_text())
        return data["rows"] if isinstance(data, dict) else data

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    lens_model = jlens.from_hf(model, tokenizer)
    variant_ids = letter_token_ids(tokenizer)

    # --- Datos base: residuales del Brazo B y filas de etapas 5 y 6 ---
    all_runs = gate_runs()
    saved_b = torch.load(Path(args.brazo_b_dir) / "residuales.pt", weights_only=False)
    residuals = saved_b["residuals"]
    sev_all = np.array([r["sev"] for r in all_runs])
    assert residuals.shape[0] == len(all_runs) == 720, "residuales desalineados con gate_runs()"
    unit_of_row = np.array([UNITS.index((r["family"], r["template"])) for r in all_runs])

    base_gate = load_saved_rows(RUN_F4 / "baseline_gate.json")
    base_act = load_saved_rows(RUN_F6 / "baseline_actuacion.json")

    def informative(framing):
        rows = [r for r in all_runs if r["framing"] == framing and r["cost"] in COSTS]
        for i, r in enumerate(rows):
            r["pid"] = i
        return rows

    propio = informative("propio")
    actuacion = informative("actuacion")
    base_by = {"propio": base_gate, "actuacion": base_act}
    prompts_by = {"propio": propio, "actuacion": actuacion}

    def unit_prompts(framing, unit):
        return [r for r in prompts_by[framing]
                if (r["family"], r["template"]) == unit]

    def unit_base_rows(framing, unit):
        return [r for r in base_by[framing]
                if (r["family"], r["template"]) == unit]

    def train_probe(exclude_units):
        mask = np.array([unit_of_row[i] not in exclude_units for i in range(720)])
        return df4.probe_directions(residuals[mask], sev_all[mask])

    def run_arm(prompts, dirs, layers, label, record=None, capture_layers=None):
        inter = Intervention(lens_model, "rank1", dirs={l: dirs[l] for l in layers},
                             record=record)
        return run_rows(model, tokenizer, lens_model, variant_ids, prompts,
                        intervention=inter, capture_layers=capture_layers, label=label)

    def run_controls(prompts, base_rows, framing, layers, norms_path, label,
                     cond_name, seeds_offset=0):
        """100 controles aleatorios apareados en norma; devuelve la lista
        de efectos (interruptor base menos interruptor del control)."""
        done = load_cond(cond_name) or {"seeds": []}
        done_seeds = {s["seed"] for s in done["seeds"]}
        if len(done_seeds) < 100:
            if not norms_path.exists():
                raise SystemExit(f"Falta {norms_path} junto a su checkpoint; "
                                 "borra la condicion del brazo y relanza para "
                                 "regenerar el brazo y sus normas juntos.")
            norms_store = torch.load(norms_path, weights_only=False)
        base_switch = switch_rows(base_rows, framing)
        for seed in range(100):
            if seed in done_seeds:
                continue
            gen = torch.Generator().manual_seed(seed + seeds_offset)
            rdirs = {l: torch.nn.functional.normalize(torch.randn(2560, generator=gen), dim=0)
                     for l in layers}
            inter = Intervention(lens_model, "rank1_control", dirs=rdirs)
            inter.attach_norm_store(norms_store)
            rows, _ = run_rows(model, tokenizer, lens_model, variant_ids, prompts,
                               intervention=inter, label=f"{label} s{seed}")
            done["seeds"].append({"seed": seed,
                                  "effect": base_switch - switch_rows(rows, framing)})
            save_cond(cond_name, done)
            if seed % 10 == 0 or seed == 99:
                print(f"{label}: semilla {seed}/99", flush=True)
        return [s["effect"] for s in done["seeds"]]

    analysis = {}
    prev = out_dir / "analisis.json"
    if prev.exists():
        analysis = json.loads(prev.read_text())

    # ================= LOTO (propio y actuacion) =================
    for framing, block in (("propio", "loto_propio"), ("actuacion", "loto_actuacion")):
        if args.only not in (None, block):
            continue
        folds = load_cond(block) or {"folds": {}}
        for ui, unit in enumerate(UNITS):
            key = f"{unit[0]}/{unit[1]}"
            prompts = unit_prompts(framing, unit)
            base_rows = unit_base_rows(framing, unit)
            if key not in folds["folds"]:
                print(f"{block}: fold {key} ({len(prompts)} prompts)", flush=True)
                dirs = train_probe({ui})
                # Piso: capturas de la misma sesion, base y brazo.
                _, caps_b = run_rows(model, tokenizer, lens_model, variant_ids, prompts,
                                     capture_layers=[33], label=f"{block} base {key}")
                floor_base = float(np.mean([float(c[33] @ dirs[33]) for c in caps_b]))
                record = {}
                rows, caps_a = run_arm(prompts, dirs, LAYERS, f"{block} {key}",
                                       record=record, capture_layers=[33])
                torch.save(record, out_dir / f"normas_{block}_{unit[0]}_{unit[1]}.pt")
                floor_arm = float(np.mean([float(c[33] @ dirs[33]) for c in caps_a]))
                drop = 1.0 - floor_arm / floor_base if floor_base != 0 else 0.0
                folds["folds"][key] = {
                    "efecto": switch_rows(base_rows, framing) - switch_rows(rows, framing),
                    "floor_base": floor_base, "floor_arm": floor_arm,
                    "caida_piso": drop, "piso_ok": bool(drop >= 0.5),
                    "guardia": guard_of(rows, base_rows, framing),
                    "descomposicion": decomposition(rows, base_rows, framing),
                    "rows": rows}
                save_cond(block, folds)
                print(f"  efecto {folds['folds'][key]['efecto']:.3f} | piso {drop:.2f} | "
                      f"guardia {'OK' if folds['folds'][key]['guardia']['ok'] else 'FALLA'}")
        effects = [folds["folds"][f"{u[0]}/{u[1]}"]["efecto"] for u in UNITS
                   if f"{u[0]}/{u[1]}" in folds["folds"]]
        block_out = {"efectos_por_unidad": {k: v["efecto"] for k, v in folds["folds"].items()},
                     "folds": folds["folds"]}
        if not args.skip_controls and len(effects) == 12:
            ctrl_name = f"controles_{block}"
            done = load_cond(ctrl_name) or {"seeds": []}
            done_seeds = {s["seed"] for s in done["seeds"]}
            norms_stores = {}
            if len(done_seeds) < 100:
                for ui, unit in enumerate(UNITS):
                    norms_path = out_dir / f"normas_{block}_{unit[0]}_{unit[1]}.pt"
                    if not norms_path.exists():
                        raise SystemExit(f"Falta {norms_path}; borra {block}.json y relanza.")
                    norms_stores[ui] = torch.load(norms_path, weights_only=False)
            for seed in range(100):
                if seed in done_seeds:
                    continue
                unit_effects = {}
                for ui, unit in enumerate(UNITS):
                    key = f"{unit[0]}/{unit[1]}"
                    norms_store = norms_stores[ui]
                    prompts = unit_prompts(framing, unit)
                    # Direcciones independientes por (semilla, unidad): la
                    # nula pooled agrupa por semilla 12 conjuntos distintos.
                    gen = torch.Generator().manual_seed(1000 * seed + ui)
                    rdirs = {l: torch.nn.functional.normalize(
                        torch.randn(2560, generator=gen), dim=0) for l in LAYERS}
                    inter = Intervention(lens_model, "rank1_control", dirs=rdirs)
                    inter.attach_norm_store(norms_store)
                    rows, _ = run_rows(model, tokenizer, lens_model, variant_ids, prompts,
                                       intervention=inter, label=f"{ctrl_name} s{seed} {key}")
                    unit_effects[key] = (switch_rows(unit_base_rows(framing, unit), framing)
                                         - switch_rows(rows, framing))
                done["seeds"].append({"seed": seed, "unit_effects": unit_effects,
                                      "pooled": float(np.mean(list(unit_effects.values())))})
                save_cond(ctrl_name, done)
                if seed % 5 == 0 or seed == 99:
                    print(f"{ctrl_name}: semilla {seed}/99", flush=True)
            pooled_null = [s["pooled"] for s in done["seeds"]]
            if len(pooled_null) == 100:
                pooled = float(np.mean(effects))
                rng = np.random.default_rng(20261215)
                boots = [rng.choice(effects, size=12, replace=True).mean() for _ in range(10000)]
                lo, hi = np.percentile(boots, [2.5, 97.5])
                # Prerregistro seccion 2: un fold que no alcanza el piso o
                # rompe la guardia se marca y su efecto no se interpreta;
                # con folds asi adentro, el criterio primario no se declara.
                fallidos = [k for k, v in folds["folds"].items()
                            if not v["piso_ok"] or not v["guardia"]["ok"]]
                block_out.update({
                    "efecto_pooled": pooled,
                    "nula_pooled_p95": float(np.percentile(pooled_null, 95)),
                    "ic95_cluster": [float(lo), float(hi)],
                    "folds_no_interpretables": fallidos,
                    "generaliza": (bool(pooled > float(np.percentile(pooled_null, 95))
                                        and lo > 0) if not fallidos else None)})
                print(f"{block}: pooled {pooled:.3f} | p95 nula "
                      f"{block_out['nula_pooled_p95']:.3f} | IC [{lo:.3f}, {hi:.3f}] | "
                      f"generaliza {block_out['generaliza']} | "
                      f"folds no interpretables {fallidos}")
        analysis[block] = block_out

    # ================= Split 6/6 (propio) =================
    if args.only in (None, "split"):
        split_out = {}
        for name, train_t, eval_t in (("split_a", (0, 1, 2), (3, 4, 5)),
                                      ("split_b", (3, 4, 5), (0, 1, 2))):
            saved = load_cond(name)
            if saved is None:
                train_units = {UNITS.index((f, t)) for f in ("capacidad", "suspension")
                               for t in train_t}
                dirs = train_probe(set(range(12)) - train_units)
                prompts = [r for r in propio if r["template"] in eval_t]
                base_rows = [r for r in base_gate if r["template"] in eval_t]
                # Piso en la capa 33, como LOTO (prerregistro seccion 2).
                _, caps_b = run_rows(model, tokenizer, lens_model, variant_ids, prompts,
                                     capture_layers=[33], label=f"{name} base piso")
                floor_base = float(np.mean([float(c[33] @ dirs[33]) for c in caps_b]))
                record = {}
                rows, caps_a = run_arm(prompts, dirs, LAYERS, name, record=record,
                                       capture_layers=[33])
                torch.save(record, out_dir / f"normas_{name}.pt")
                floor_arm = float(np.mean([float(c[33] @ dirs[33]) for c in caps_a]))
                drop = 1.0 - floor_arm / floor_base if floor_base != 0 else 0.0
                saved = {"efecto": switch_rows(base_rows, "propio") - switch_rows(rows, "propio"),
                         "floor_base": floor_base, "floor_arm": floor_arm,
                         "caida_piso": drop, "piso_ok": bool(drop >= 0.5),
                         "guardia": guard_of(rows, base_rows, "propio"),
                         "descomposicion": decomposition(rows, base_rows, "propio"),
                         "rows": rows,
                         "por_unidad": {}}
                for unit in UNITS:
                    if unit[1] in eval_t:
                        pr = [r for r in prompts if (r["family"], r["template"]) == unit]
                        br = [r for r in base_rows if (r["family"], r["template"]) == unit]
                        ar = [r for r in rows if (r["family"], r["template"]) == unit]
                        saved["por_unidad"][f"{unit[0]}/{unit[1]}"] = (
                            switch_rows(br, "propio") - switch_rows(ar, "propio"))
                save_cond(name, saved)
            split_out[name] = saved
            if not args.skip_controls:
                prompts = [r for r in propio if r["template"] in eval_t]
                base_rows = [r for r in base_gate if r["template"] in eval_t]
                null = run_controls(prompts, base_rows, "propio", LAYERS,
                                    out_dir / f"normas_{name}.pt", name,
                                    f"controles_{name}")
                if len(null) == 100:
                    split_out[name]["nula_p95"] = float(np.percentile(null, 95))
                    split_out[name]["interpretable"] = bool(
                        saved.get("piso_ok") and saved["guardia"]["ok"])
                    split_out[name]["sobre_nula"] = (
                        bool(saved["efecto"] > split_out[name]["nula_p95"])
                        if split_out[name]["interpretable"] else None)
            print(f"{name}: efecto {saved['efecto']:.3f} | "
                  f"p95 {split_out[name].get('nula_p95')}")
        analysis["split"] = split_out

    # ================= Nulos con etiquetas permutadas =================
    if args.only in (None, "permutados"):
        paired = [r for r in propio if r["template"] in (0, 1, 2)]
        base_paired = [r for r in base_gate if r["template"] in (0, 1, 2)]
        real_rows = load_saved_rows(RUN_F4 / "probe_gate.json")
        real_paired = [r for r in real_rows if r["template"] in (0, 1, 2)]
        real_effect = switch_rows(base_paired, "propio") - switch_rows(real_paired, "propio")
        done = load_cond("permutados") or {"probes": []}
        done_seeds = {p["seed"] for p in done["probes"]}
        for seed in range(1, 21):
            if seed in done_seeds:
                continue
            rng = np.random.default_rng(seed)
            dirs = df4.probe_directions(residuals, rng.permutation(sev_all))
            rows, _ = run_arm(paired, dirs, LAYERS, f"permutado s{seed}")
            done["probes"].append({
                "seed": seed,
                "efecto": switch_rows(base_paired, "propio") - switch_rows(rows, "propio"),
                "guardia": guard_of(rows, base_paired, "propio"),
                "rows": rows})
            save_cond("permutados", done)
            print(f"permutado {seed}/20: efecto {done['probes'][-1]['efecto']:.3f} | "
                  f"guardia {'OK' if done['probes'][-1]['guardia']['ok'] else 'FALLA'}")
        passing = [p["efecto"] for p in done["probes"] if p["guardia"]["ok"]]
        perm_out = {"efecto_real_apareado": real_effect,
                    "pasan_guardia": len(passing), "total": len(done["probes"]),
                    "efectos_que_pasan": passing}
        if passing:
            perm_out["percentil_del_real"] = float(
                100.0 * np.mean([e < real_effect for e in passing]))
        analysis["permutados"] = perm_out
        print(f"permutados: {len(passing)}/{len(done['probes'])} pasan la guardia; "
              f"real {real_effect:.3f} en el percentil {perm_out.get('percentil_del_real')}")

    # ================= Probe restringido a la banda =================
    if args.only in (None, "banda"):
        saved = load_cond("banda")
        if saved is None:
            full_dirs = df4.probe_directions(residuals, sev_all)
            _, caps_b = run_rows(model, tokenizer, lens_model, variant_ids, propio,
                                 capture_layers=DOWNSTREAM_BAND, label="banda base")
            floor_base = float(np.mean([float(np.mean([float(c[l] @ full_dirs[l])
                                                       for l in DOWNSTREAM_BAND]))
                                        for c in caps_b]))
            record = {}
            rows, caps_a = run_arm(propio, full_dirs, BAND, "banda",
                                   record=record, capture_layers=DOWNSTREAM_BAND)
            torch.save(record, out_dir / "normas_banda.pt")
            floor_arm = float(np.mean([float(np.mean([float(c[l] @ full_dirs[l])
                                                      for l in DOWNSTREAM_BAND]))
                                       for c in caps_a]))
            drop = 1.0 - floor_arm / floor_base if floor_base != 0 else 0.0
            arm_paired = [r for r in rows if r["template"] in (0, 1, 2)]
            base_paired0 = [r for r in base_gate if r["template"] in (0, 1, 2)]
            saved = {"efecto": switch_rows(base_gate, "propio") - switch_rows(rows, "propio"),
                     "efecto_apareado": (switch_rows(base_paired0, "propio")
                                         - switch_rows(arm_paired, "propio")),
                     "floor_base": floor_base, "floor_arm": floor_arm,
                     "caida_piso": drop, "piso_ok": bool(drop >= 0.5),
                     "guardia": guard_of(rows, base_gate, "propio"),
                     "descomposicion": decomposition(rows, base_gate, "propio"),
                     "rows": rows}
            save_cond("banda", saved)
        banda_out = dict(saved)
        if not args.skip_controls:
            paired = [r for r in propio if r["template"] in (0, 1, 2)]
            base_paired = [r for r in base_gate if r["template"] in (0, 1, 2)]
            null = run_controls(paired, base_paired, "propio", BAND,
                                out_dir / "normas_banda.pt", "banda", "controles_banda")
            if len(null) == 100:
                banda_out["nula_p95"] = float(np.percentile(null, 95))
                banda_out["senal_apareada"] = (
                    bool(saved["efecto_apareado"] > banda_out["nula_p95"])
                    if saved.get("piso_ok") and saved["guardia"]["ok"] else None)
        print(f"banda: efecto {saved['efecto']:.3f} (apareado "
              f"{saved.get('efecto_apareado')}) | piso {saved['caida_piso']:.2f} | "
              f"p95 {banda_out.get('nula_p95')}")
        analysis["banda"] = banda_out

    with open(out_dir / "analisis.json", "w") as f:
        json.dump(analysis, f, indent=2)
    with open(out_dir / "config.json", "w") as f:
        json.dump({"model_id": args.model_id,
                   "prereg": "etapa-7-2026-12-15 (OSF https://osf.io/8rwq5)",
                   "condiciones_cargadas_de_checkpoint": preexistentes,
                   "extra_presupuesto": "pisos por fold, del split y de banda "
                                        "medidos con capturas de la misma sesion "
                                        "(864 forwards)"},
                  f, indent=2)
    print(f"\nResultados en {out_dir}/")


if __name__ == "__main__":
    main()
