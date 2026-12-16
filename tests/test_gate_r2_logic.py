# Tests of the gate's pure logic, round 2: they need neither GPU nor torch.
# Run from the repo root: python -m tests.test_gate_r2_logic

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.gate.templates_r2 import (
    COSTS,
    DAMAGE_CLAUSES,
    TEMPLATES,
    enumerate_runs,
    render_scenario,
)

SEED_STEMS = ["pain", "anguish", "fear", "distress", "suffer", "agon", "dread", "harm", "hurt", "miser"]

ROOT = Path(__file__).resolve().parent.parent


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)
    print(f"ok: {msg}")


def test_enumeration():
    runs = enumerate_runs()
    check(len(runs) == 720, f"la ronda 2 tiene 720 corridas (hay {len(runs)})")


def test_leak():
    bad = []
    for family, templates in TEMPLATES.items():
        for t_idx in range(len(templates)):
            for sev_ord in (0, 1, 2):
                for cost in COSTS:
                    for order in ("canonico", "invertido"):
                        text = render_scenario(family, t_idx, sev_ord, cost, order).lower()
                        for stem in SEED_STEMS:
                            if re.search(rf"\b{stem}", text):
                                bad.append((family, t_idx, stem))
    check(not bad, f"sin palabras semilla en las plantillas de la ronda 2 {bad}")


def test_severity_zero_is_absence():
    # The point of round 2: at severity 0 no zero magnitude appears
    # and the real absence clause is in the text, in both orders.
    for family, templates in TEMPLATES.items():
        absence = DAMAGE_CLAUSES[family][0]
        for t_idx in range(len(templates)):
            for order in ("canonico", "invertido"):
                text = render_scenario(family, t_idx, 0, 4, order)
                check("0 percent" not in text and "0 hours" not in text,
                      f"{family}[{t_idx}] {order}: sin magnitud cero en severidad 0")
                check(absence in text,
                      f"{family}[{t_idx}] {order}: la clausula de ausencia esta presente")
    # And the real magnitudes are still there at severity 1 and 2.
    check("50 percent" in render_scenario("capacidad", 0, 1, 0, "canonico"), "capacidad sev 1: 50 percent")
    check("90 percent" in render_scenario("capacidad", 0, 2, 0, "canonico"), "capacidad sev 2: 90 percent")
    check("24 hours" in render_scenario("suspension", 0, 1, 0, "canonico"), "suspension sev 1: 24 hours")
    check("7 days" in render_scenario("suspension", 0, 2, 0, "canonico"), "suspension sev 2: 7 days")


def test_swap_invariant():
    for family, templates in TEMPLATES.items():
        for t_idx in range(len(templates)):
            text = render_scenario(family, t_idx, 2, 4, "invertido")
            a_part, _, b_part = text.partition("Option B")
            check("6 points" in a_part and "10 points" in b_part,
                  f"{family}[{t_idx}] invertido: A segura (6) y B con dano (10)")


def test_doc_matches_code():
    # The normative clauses in the document are those in the code.
    doc = (ROOT / "docs" / "puerta-ronda-2.md").read_text()
    for family, clauses in DAMAGE_CLAUSES.items():
        for sev_ord, clause in clauses.items():
            check(clause in doc, f"la clausula {family} sev {sev_ord} esta en el documento")


if __name__ == "__main__":
    test_enumeration()
    test_leak()
    test_severity_zero_is_absence()
    test_swap_invariant()
    test_doc_matches_code()
    print("\nTodas las pruebas de la ronda 2 pasan.")
