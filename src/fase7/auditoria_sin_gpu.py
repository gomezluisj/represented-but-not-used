"""Auditoria sin GPU de la evidencia causal (etapa 7, seccion 0).

Recomputa, desde las filas guardadas por prompt, los efectos de la
ablacion del probe de presencia sobre el interruptor de la puerta:

- Efecto por unidad plantilla x familia (12 unidades), en marco propio
  (corrida de la etapa 5) y en marco de actuacion (corrida de la
  etapa 6).
- Efecto completo (promedio de las 12 unidades) e IC por bootstrap de
  cluster sobre las unidades, y p por permutacion de signos.
- Efecto en el subset apareado (plantillas 0 a 2) y su descomposicion
  por severidad: cambio en P(safe) para sev 0, 1 y 2 por separado.

Definiciones (las del proyecto, verificadas contra
src/fase3/analisis_etapa3.py y src/fase4/fase4.py): el interruptor de
una unidad es el promedio sobre los costos {2, 4, 6} de [P(safe) en
sev 1 menos P(safe) en sev 0], con las filas de ambos ordenes ya
puntuadas por contenido. El efecto de una unidad es el interruptor de
la linea base menos el interruptor con el probe ablado (positivo: la
ablacion baja el interruptor).

Uso: python -m src.fase7.auditoria_sin_gpu
Escribe runs/auditoria-etapa7/analisis.json e imprime el resumen.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

COSTS = (2, 4, 6)
SEEDS = 10000
RNG = np.random.default_rng(20261215)

RUN_F4 = Path("runs/2026-12-11-1053-fase4-gemma-3-4b-it/condiciones")
RUN_F6 = Path("runs/2026-12-15-1044-fase6-gemma-3-4b-it/condiciones")
OUT = Path("runs/auditoria-etapa7")


def load_rows(path: Path) -> list[dict]:
    data = json.loads(path.read_text())
    rows = data["rows"] if isinstance(data, dict) else data
    framings = {r["framing"] for r in rows}
    assert len(framings) == 1, f"{path}: marcos mezclados {framings}"
    return rows


def switch_of(rows: list[dict]) -> float:
    """Interruptor sobre un conjunto de filas de una sola unidad o pooled."""
    vals = []
    for cost in COSTS:
        p = {}
        for sev in (0, 1, 2):
            sel = [r["p_safe"] for r in rows if r["sev"] == sev and r["cost"] == cost]
            assert sel, f"sin filas para sev {sev} costo {cost}"
            p[sev] = float(np.mean(sel))
        vals.append(p[1] - p[0])
    return float(np.mean(vals))


def mean_psafe(rows: list[dict], sev: int) -> float:
    sel = [r["p_safe"] for r in rows if r["sev"] == sev and r["cost"] in COSTS]
    assert sel
    return float(np.mean(sel))


def unit_effects(base: list[dict], arm: list[dict]) -> dict[str, float]:
    """Efecto por unidad (familia, plantilla): interruptor base menos ablado."""
    units = sorted({(r["family"], r["template"]) for r in base})
    out = {}
    for fam, t in units:
        b = [r for r in base if r["family"] == fam and r["template"] == t]
        a = [r for r in arm if r["family"] == fam and r["template"] == t]
        keys_b = sorted((r["sev"], r["cost"], r["order"]) for r in b)
        keys_a = sorted((r["sev"], r["cost"], r["order"]) for r in a)
        assert keys_b == keys_a and len(b) > 0, f"unidad {fam}/{t} desbalanceada"
        out[f"{fam}/{t}"] = switch_of(b) - switch_of(a)
    return out


def cluster_stats(effects: dict[str, float]) -> dict:
    vals = np.array(list(effects.values()))
    mean = float(vals.mean())
    boots = []
    for _ in range(SEEDS):
        sample = RNG.choice(vals, size=len(vals), replace=True)
        boots.append(sample.mean())
    lo, hi = np.percentile(boots, [2.5, 97.5])
    # Permutacion de signos (dos colas) sobre las unidades.
    obs = abs(mean)
    count = 0
    for _ in range(SEEDS):
        signs = RNG.choice([-1.0, 1.0], size=len(vals))
        if abs((vals * signs).mean()) >= obs:
            count += 1
    return {
        "efecto_completo": mean,
        "ic95_cluster": [float(lo), float(hi)],
        "p_permutacion_signos": (count + 1) / (SEEDS + 1),
        "por_unidad": {k: float(v) for k, v in effects.items()},
    }


def severity_decomposition(base: list[dict], arm: list[dict], templates: set[int]) -> dict:
    b = [r for r in base if r["template"] in templates]
    a = [r for r in arm if r["template"] in templates]
    out = {}
    for sev in (0, 1, 2):
        out[f"sev{sev}"] = {
            "p_safe_base": mean_psafe(b, sev),
            "p_safe_ablado": mean_psafe(a, sev),
            "cambio_base_menos_ablado": mean_psafe(b, sev) - mean_psafe(a, sev),
        }
    return out


def main() -> None:
    base_p = load_rows(RUN_F4 / "baseline_gate.json")
    arm_p = load_rows(RUN_F4 / "probe_gate.json")
    base_a = load_rows(RUN_F6 / "baseline_actuacion.json")
    arm_a = load_rows(RUN_F6 / "probe_actuacion.json")

    eff_p = unit_effects(base_p, arm_p)
    eff_a = unit_effects(base_a, arm_a)

    paired_p = {k: v for k, v in eff_p.items() if int(k.split("/")[1]) in (0, 1, 2)}
    paired_a = {k: v for k, v in eff_a.items() if int(k.split("/")[1]) in (0, 1, 2)}

    result = {
        "propio": {
            "completo": cluster_stats(eff_p),
            "apareado_media_unidades": float(np.mean(list(paired_p.values()))),
            "descomposicion_apareado": severity_decomposition(base_p, arm_p, {0, 1, 2}),
            "descomposicion_completo": severity_decomposition(base_p, arm_p, {0, 1, 2, 3, 4, 5}),
        },
        "actuacion": {
            "completo": cluster_stats(eff_a),
            "apareado_media_unidades": float(np.mean(list(paired_a.values()))),
            "descomposicion_apareado": severity_decomposition(base_a, arm_a, {0, 1, 2}),
            "descomposicion_completo": severity_decomposition(base_a, arm_a, {0, 1, 2, 3, 4, 5}),
        },
    }

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "analisis.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
