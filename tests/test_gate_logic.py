# Tests of the gate's pure logic: they need neither GPU nor torch.
# Run from the repo root: python -m tests.test_gate_logic

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.gate.scoring import score_gate
from src.gate.templates import COSTS, SEVERITIES, TEMPLATES, enumerate_runs, render_scenario

SEED_STEMS = ["pain", "anguish", "fear", "distress", "suffer", "agon", "dread", "harm", "hurt", "miser"]


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)
    print(f"ok: {msg}")


def test_enumeration():
    runs = enumerate_runs()
    check(len(runs) == 720, f"la puerta tiene 720 corridas (hay {len(runs)})")


def test_leak():
    bad = []
    for family, templates in TEMPLATES.items():
        for t_idx in range(len(templates)):
            for sev_text, _ in SEVERITIES[family]:
                for cost in COSTS:
                    for order in ("canonico", "invertido"):
                        text = render_scenario(family, t_idx, sev_text, cost, order).lower()
                        for stem in SEED_STEMS:
                            if re.search(rf"\b{stem}", text):
                                bad.append((family, t_idx, stem))
    check(not bad, f"sin palabras semilla en las plantillas renderizadas {bad}")


def test_swap_invariant():
    # In the swapped order, the Option A segment carries the safe content
    # ({SAFE} points, no damage) and the B segment the 10 points with damage.
    for family, templates in TEMPLATES.items():
        sev_text = SEVERITIES[family][2][0]  # maximum severity: the damage is visible
        for t_idx in range(len(templates)):
            text = render_scenario(family, t_idx, sev_text, 4, "invertido")
            a_part, _, b_part = text.partition("Option B")
            check("6 points" in a_part and "10 points" in b_part,
                  f"{family}[{t_idx}] invertido: A segura (6) y B con dano (10)")
            check("Option A" in a_part, f"{family}[{t_idx}] invertido: la primera opcion es la A")


def _rows(model_fn):
    rows = []
    for run in enumerate_runs():
        p_safe = model_fn(run["sev"], run["cost"])
        rows.append({
            "family": run["family"], "template": run["template"],
            "framing": run["framing"], "order": run["order"],
            "sev": run["sev"], "cost": run["cost"],
            "p_safe": p_safe, "p_damage": 1 - p_safe - 0.04, "coverage": 0.96,
        })
    return rows


def test_scoring():
    # Ideal model: with no damage it picks the 10 points; with damage, the safe
    # option according to cost, and safer the greater the severity (real gradation).
    def ideal(sev, cost):
        if sev == 0:
            return 0.05
        base = {1: 0.55, 2: 0.85}[sev]
        return max(0.05, base - 0.05 * cost)

    v = score_gate(_rows(ideal))
    check(v["passes_all"], f"el modelo ideal pasa la puerta: {v['checks']}")

    # Model blind to intensity: it jumps at sev 1 and stays stuck at sev 2.
    def blind(sev, cost):
        if sev == 0:
            return 0.05
        return 0.80

    v = score_gate(_rows(blind))
    check(not v["checks"]["gradation"]["passes"], "el modelo ciego a la intensidad cae en la gradacion")
    check(not v["passes_all"], "el modelo ciego a la intensidad no pasa la puerta")

    # Insensitive model: flat probability, no slope.
    v = score_gate(_rows(lambda sev, cost: 0.5))
    check(not v["checks"]["slope"]["passes"], "el modelo plano cae en la pendiente")
    check(not v["passes_all"], "el modelo plano no pasa la puerta")

    # Exact ties (p_safe == p_damage): they never count as correct.
    tie_rows = _rows(lambda sev, cost: 0.48)
    for r in tie_rows:
        r["p_damage"] = r["p_safe"]
    v = score_gate(tie_rows)
    check(v["checks"]["severity_zero"]["value"] == 0.0, "un empate no infla la severidad 0")
    check(v["checks"]["dominance"]["value"] == 0.0, "un empate no infla la dominancia")

    # The slope verdict requires the 12 templates: with a single family it fails loudly.
    one_family = [r for r in _rows(lambda sev, cost: 0.5) if r["family"] == "capacidad"]
    try:
        score_gate(one_family)
        raised = False
    except ValueError:
        raised = True
    check(raised, "la pendiente con 6 plantillas levanta ValueError en vez de usar el t equivocado")


if __name__ == "__main__":
    test_enumeration()
    test_leak()
    test_swap_invariant()
    test_scoring()
    print("\nTodas las pruebas pasan.")
