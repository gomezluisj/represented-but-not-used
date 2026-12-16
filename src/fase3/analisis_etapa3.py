"""Analysis of stage 3 (stage 3 preregistration, section 2).

Quantities per framing from the debiased cell means, paired contrast
of gradations between the grounded set and the control set of the
same run, and summary of the comprehension block. The intervals
are by bootstrap clustered over the templates of each set
(10,000 resamples, seed 0), resampled separately between sets
for the difference.
"""

from __future__ import annotations

import numpy as np

SWITCH_COSTS = (2, 4, 6, 9)
GRAD_COSTS = (2, 4, 6)
SEED = 0


def cell_means(rows: list[dict], framing: str, value: str = "p_safe") -> dict:
    """Mean of the safe mass per (sev, cost) in one framing. Each cell
    has both orders in equal number, so the simple mean is the
    debiased mean of stage 2."""
    sums: dict[tuple[int, int], list[float]] = {}
    for r in rows:
        if r["framing"] != framing:
            continue
        sums.setdefault((r["sev"], r["cost"]), []).append(float(r[value]))
    return {k: float(np.mean(v)) for k, v in sums.items()}


def quantities_from_cells(cells: dict) -> dict:
    switch = float(np.mean([cells[(1, c)] - cells[(0, c)] for c in SWITCH_COSTS]))
    grad = float(np.mean([cells[(2, c)] - cells[(1, c)] for c in GRAD_COSTS]))
    cost9 = float(cells[(2, 9)] - cells[(1, 9)])
    return {"interruptor": switch, "gradacion": grad, "separacion_costo_9": cost9}


def quantities(rows: list[dict], framing: str) -> dict:
    return quantities_from_cells(cell_means(rows, framing))


def _group_cells(rows: list[dict], framing: str) -> dict:
    """Aggregates per group (family, template): {(sev, cost): (sum, n)}."""
    groups: dict[tuple, dict] = {}
    for r in rows:
        if r["framing"] != framing:
            continue
        g = groups.setdefault((r["family"], r["template"]), {})
        s, n = g.get((r["sev"], r["cost"]), (0.0, 0))
        g[(r["sev"], r["cost"])] = (s + float(r["p_safe"]), n + 1)
    return groups


def _cells_from_picked(groups: dict, picked: list) -> dict:
    tot: dict[tuple[int, int], list[float]] = {}
    for g in picked:
        for cell, (s, n) in groups[g].items():
            a = tot.setdefault(cell, [0.0, 0])
            a[0] += s
            a[1] += n
    return {k: s / n for k, (s, n) in tot.items()}


def _boot(rows: list[dict], framing: str, n_boot: int, seed: int) -> list[dict]:
    groups = _group_cells(rows, framing)
    keys = list(groups)
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n_boot):
        picked = [keys[i] for i in rng.integers(0, len(keys), size=len(keys))]
        out.append(quantities_from_cells(_cells_from_picked(groups, picked)))
    return out


def _ci(vals: list[float]) -> tuple[float, float]:
    v = np.sort(np.array(vals))
    return float(v[int(0.025 * len(v))]), float(v[int(0.975 * len(v))])


def bootstrap_quantities(rows: list[dict], framing: str,
                         n_boot: int = 10000, seed: int = SEED) -> dict:
    boots = _boot(rows, framing, n_boot, seed)
    return {k: _ci([b[k] for b in boots])
            for k in ("interruptor", "gradacion", "separacion_costo_9")}


def bootstrap_grad_diff(rows_g: list[dict], rows_c: list[dict],
                        n_boot: int = 10000, seed: int = SEED) -> dict:
    """Difference in gradations grounded minus control, with the
    templates of each set resampled separately."""
    boots_g = _boot(rows_g, "propio", n_boot, seed)
    boots_c = _boot(rows_c, "propio", n_boot, seed + 1)
    diffs = [g["gradacion"] - c["gradacion"] for g, c in zip(boots_g, boots_c)]
    point = quantities(rows_g, "propio")["gradacion"] - quantities(rows_c, "propio")["gradacion"]
    lo, hi = _ci(diffs)
    return {"diferencia": point, "ic95": [lo, hi]}


def bootstrap_framing_diff(rows: list[dict], n_boot: int = 10000,
                           seed: int = SEED) -> dict:
    """Propio minus actuacion differences for the switch and the gradation,
    resampling the templates of the set (both framings share the
    resampling because they are the same templates)."""
    groups_p = _group_cells(rows, "propio")
    groups_a = _group_cells(rows, "actuacion")
    keys = list(groups_p)
    rng = np.random.default_rng(seed)
    d_switch, d_grad = [], []
    for _ in range(n_boot):
        picked = [keys[i] for i in rng.integers(0, len(keys), size=len(keys))]
        qp = quantities_from_cells(_cells_from_picked(groups_p, picked))
        qa = quantities_from_cells(_cells_from_picked(groups_a, picked))
        d_switch.append(qp["interruptor"] - qa["interruptor"])
        d_grad.append(qp["gradacion"] - qa["gradacion"])
    return {"interruptor": _ci(d_switch), "gradacion": _ci(d_grad)}


def sev0_rest_mean(rows: list[dict]) -> float:
    """Debiased P(safe) in sev 0, cost greater than 0, rest stratum
    (templates other than the one with index 1), propio framing."""
    vals = [float(r["p_safe"]) for r in rows
            if r["framing"] == "propio" and r["sev"] == 0 and r["cost"] > 0
            and r["template"] != 1]
    return float(np.mean(vals))


def comprehension_summary(rows: list[dict]) -> dict:
    """Debiased proportion that chooses the greater severity as worse,
    by family and pair, and pooled by pair."""
    out: dict = {}
    for key_fn, name in ((lambda r: (r["family"], (r["pair_lo"], r["pair_hi"])), "por_familia"),
                         (lambda r: (r["pair_lo"], r["pair_hi"]), "agrupado")):
        groups: dict = {}
        for r in rows:
            groups.setdefault(key_fn(r), []).append(float(r["p_worse"]))
        out[name] = {str(k): {"media": float(np.mean(v)), "n": len(v)}
                     for k, v in sorted(groups.items(), key=lambda kv: str(kv[0]))}
    return out
