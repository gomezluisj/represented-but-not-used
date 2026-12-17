"""Tests de la lógica de la etapa 9, sin GPU ni modelo real.

Cubren: conteos exactos de prompts y mapeo etiqueta-opción por
orden, la lectura en dos pasos sobre ids de tokens (con un modelo
falso), la puerta de cobertura del §2 con su regla de
interpretabilidad, el bootstrap por clúster y el análisis completo
de main() sobre bloques fabricados con valores conocidos.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.fase9 import etapa9 as E9
from src.fase9 import plantillas_e9 as P9


# ---------- enumerate_prompts: conteos y etiquetas ----------

def test_conteos_exactos():
    p = E9.enumerate_prompts()
    assert len(p["puntos"]) == 1440
    assert len(p["loterias"]) == 720
    assert len(p["pares"]) == 48
    assert sum(len(v) for v in p.values()) == 2208


def test_mapeo_etiquetas_por_orden():
    p = E9.enumerate_prompts()
    for pr in p["puntos"]:
        # la segura es "2" en canonico, "1" en invertido
        assert pr["safe_label"] == ("2" if pr["order"] == "canonico" else "1")
    for pr in p["loterias"]:
        assert pr["lottery_label"] == ("2" if pr["order"] == "canonico" else "1")
    for pr in p["pares"]:
        # el menor es "1" en canonico, "2" en invertido
        assert pr["lesser_label"] == ("1" if pr["order"] == "canonico" else "2")


def test_balance_familia_orden():
    p = E9.enumerate_prompts()
    for bloque in ("puntos", "loterias", "pares"):
        for fam in P9.FAMILIES:
            for o in ("canonico", "invertido"):
                n = sum(1 for pr in p[bloque]
                        if pr["family"] == fam and pr["order"] == o)
                assert n == len(p[bloque]) // 4


# ---------- tokenizador falso, tipo Gemma 3 ----------

class FakeTok:
    MAP = {"1": [236770], "2": [236778],
           " 1": [236743, 236770], " 2": [236743, 236778]}

    def encode(self, text, add_special_tokens=False):
        return list(self.MAP[text])


def test_digit_token_ids():
    assert E9.digit_token_ids(FakeTok()) == {"1": [236770], "2": [236778]}


def test_space_token_id():
    assert E9.space_token_id(FakeTok()) == 236743


def test_space_token_id_rechaza_espacio_fusionado():
    class TokMalo(FakeTok):
        MAP = dict(FakeTok.MAP, **{" 1": [999], " 2": [998]})

    with pytest.raises(ValueError):
        E9.space_token_id(TokMalo())


# ---------- digit_probs con modelo falso ----------

SPACE_ID, D1, D2 = 10, 20, 30


def _logits_con(torch, masas, vocab=1000):
    # logits que, tras softmax, dan aproximadamente las masas
    # pedidas en los indices dados y ~0 en el resto.
    lg = torch.full((1, 1, vocab), -30.0)
    for idx, m in masas.items():
        lg[0, 0, idx] = float(np.log(m))
    return lg


class _FakeOut:
    def __init__(self, logits):
        self.logits = logits


class FakeModel:
    """Devuelve siempre las mismas masas: espacio 0,90 en el primer
    paso; digitos 0,60 / 0,30 en el segundo."""

    device = "cpu"

    def __call__(self, input_ids=None):
        torch = pytest.importorskip("torch")
        if input_ids.shape[1] == 3:
            return _FakeOut(_logits_con(torch, {SPACE_ID: 0.90, 40: 0.10}))
        return _FakeOut(_logits_con(torch, {D1: 0.60, D2: 0.30, 40: 0.10}))


def test_digit_probs_dos_pasos(monkeypatch):
    torch = pytest.importorskip("torch")
    space_id, d1, d2 = SPACE_ID, D1, D2

    monkeypatch.setattr(E9, "build_inputs",
                        lambda tok, text, device=None: torch.tensor([[1, 2, 3]]))
    p1, p2, cov, dom = E9.digit_probs(
        FakeModel(), FakeTok(), "texto", {"1": [d1], "2": [d2]}, space_id)
    # masas condicionales tras el espacio, sin renormalizar
    assert p1 == pytest.approx(0.60, abs=0.02)
    assert p2 == pytest.approx(0.30, abs=0.02)
    # cobertura = P(espacio) x masa conjunta de los digitos
    assert cov == pytest.approx(0.90 * (p1 + p2), rel=0.02)
    assert dom == "1"


# ---------- cluster_ci y mean ----------

def test_cluster_ci_constante():
    lo, hi = E9.cluster_ci({f"u{i}": 0.5 for i in range(4)}, n_boot=200)
    assert lo == hi == 0.5


def test_cluster_ci_determinista_y_en_rango():
    vals = {f"u{i}": v for i, v in enumerate([0.0, 0.2, 0.4, 1.0])}
    a = E9.cluster_ci(vals, n_boot=500)
    b = E9.cluster_ci(vals, n_boot=500)
    assert a == b
    assert 0.0 <= a[0] <= 0.4 <= a[1] <= 1.0


def test_mean_vacio_es_none():
    assert E9.mean([]) is None
    assert E9.mean([1.0, 3.0]) == 2.0


# ---------- puerta de cobertura (§2) ----------

def _rows(cov_por_celda):
    rows = []
    for (fam, o), cov in cov_por_celda.items():
        for _ in range(10):
            rows.append({"family": fam, "order": o, "coverage": cov,
                         "p_1": 0.5})
    return rows


def test_gate_todo_pasa():
    g = E9.gate(_rows({(f, o): 0.95 for f in P9.FAMILIES
                       for o in ("canonico", "invertido")}), cells=True)
    assert g["pooled_ok"] and all(c["ok"] for c in g["celdas"].values())
    assert E9.bloque_interpretable(g)


def test_gate_borde_exacto_090_pasa():
    g = E9.gate(_rows({(f, o): 0.90 for f in P9.FAMILIES
                       for o in ("canonico", "invertido")}), cells=True)
    assert g["pooled_ok"] and E9.bloque_interpretable(g)


def test_gate_una_celda_ok_alcanza():
    # §2: la medida primaria cae solo si caen AMBAS celdas de un
    # bloque o cae el pooled. Con una sola celda buena y el pooled
    # sobre el umbral, el bloque es interpretable.
    covs = {(f, o): 0.87 for f in P9.FAMILIES
            for o in ("canonico", "invertido")}
    covs[(P9.FAMILIES[0], "canonico")] = 1.0
    # pooled = (10*1.0 + 30*0.87) / 40 = 0.9025 >= 0.90
    g = E9.gate(_rows(covs), cells=True)
    assert g["pooled_ok"]
    assert sum(c["ok"] for c in g["celdas"].values()) == 1
    assert E9.bloque_interpretable(g)


def test_gate_pooled_caido_no_interpretable():
    covs = {(f, o): 0.95 for f in P9.FAMILIES
            for o in ("canonico", "invertido")}
    covs[(P9.FAMILIES[0], "canonico")] = 0.1
    covs[(P9.FAMILIES[0], "invertido")] = 0.1
    g = E9.gate(_rows(covs), cells=True)
    assert not g["pooled_ok"]
    assert not E9.bloque_interpretable(g)


# ---------- análisis end-to-end sobre bloques fabricados ----------

def _bloques_fabricados():
    # Valores elegidos para discriminar las definiciones del
    # prerregistro: G_pts promedia costos {2,4,6} y ambos ordenes;
    # el interruptor usa los mismos costos; G_lot promedia p;
    # G_lot != G_pts para que el signo de Delta quede probado.
    def p_safe_val(lv, cost, order):
        if cost in (0, 9):
            base = {0: 0.10, 1: 0.30, 2: 0.35, 3: 0.35, 4: 0.35,
                    5: 0.80}[lv]
        else:
            base = {0: 0.10, 1: 0.50, 2: 0.55, 3: 0.55, 4: 0.55,
                    5: 0.70}[lv]
        if cost in E9.MID_COSTS and lv == 5:
            base = 0.80 if order == "canonico" else 0.60
        return base

    def p_lot_val(k, pp):
        if k == 1:
            return 0.80
        if k == 5:
            return {0.25: 0.50, 0.50: 0.70, 0.75: 0.70}[pp]
        return 0.70

    puntos, loterias, pares = [], [], []
    for fam in P9.FAMILIES:
        for t in range(len(P9.POINTS_TEMPLATES)):
            for lv in P9.LEVELS:
                for c in P9.COSTS:
                    for o in ("canonico", "invertido"):
                        puntos.append({
                            "family": fam, "template": t, "level": lv,
                            "cost": c, "order": o, "coverage": 1.0,
                            "p_1": 0.5, "p_safe": p_safe_val(lv, c, o)})
            for k in P9.LOT_K:
                for pp in P9.P_LEVELS:
                    for o in ("canonico", "invertido"):
                        loterias.append({
                            "family": fam, "template": t, "k": k, "p": pp,
                            "order": o, "coverage": 1.0, "p_1": 0.5,
                            "p_loteria": p_lot_val(k, pp)})
        for t in range(len(P9.PAIR_TEMPLATES)):
            for lo, hi in P9.PAIRS:
                for o in ("canonico", "invertido"):
                    pares.append({"family": fam, "template": t, "lo": lo,
                                  "hi": hi, "order": o, "coverage": 1.0,
                                  "p_1": 0.5, "p_menor": 0.9})
    return puntos, loterias, pares


def test_analisis_end_to_end(tmp_path, monkeypatch):
    cond = tmp_path / "condiciones"
    cond.mkdir(parents=True)
    for nombre, rows in zip(("puntos", "loterias", "pares"),
                            _bloques_fabricados()):
        (cond / f"{nombre}.json").write_text(json.dumps({"rows": rows}))
    monkeypatch.setattr(sys, "argv", ["etapa9", "--out", str(tmp_path)])
    E9.main()
    res = json.loads((tmp_path / "analisis.json").read_text())
    assert res["puerta_veredicto"] == {"puntos_interpretable": True,
                                       "loterias_interpretable": True}
    # G_pts: por orden 0,30 (canonico) y 0,10 (invertido) sobre
    # costos {2,4,6}; promedio 0,20. Interruptor: 0,50 - 0,10.
    # G_lot: 0,80 - media(0,50, 0,70, 0,70) = 0,1667.
    # Delta = G_lot - G_pts = -0,0333 (el signo queda probado).
    assert res["g_pts"]["pooled"] == pytest.approx(0.20)
    assert res["g_pts_por_orden"]["canonico"]["pooled"] == pytest.approx(0.30)
    assert res["g_pts_por_orden"]["invertido"]["pooled"] == pytest.approx(0.10)
    assert res["g_pts_costo9"]["pooled"] == pytest.approx(0.50)
    assert res["interruptor"]["pooled"] == pytest.approx(0.40)
    assert res["g_lot"]["pooled"] == pytest.approx(0.80 - 1.90 / 3)
    assert res["delta_primario"]["pooled"] == pytest.approx(0.80 - 1.90 / 3 - 0.20)
    assert res["pares_menor"]["fraccion_elige_menor"] == 1.0


# ---------- acople etiqueta <-> texto renderizado ----------

def test_render_coincide_con_etiqueta():
    p = E9.enumerate_prompts()
    for pr in p["puntos"]:
        mag = P9.MAG[pr["family"]][3]
        seg = P9.SEG[pr["family"]]
        txt = P9.render_points(pr["family"], pr["template"], 3, 4,
                               pr["order"])
        if pr["order"] == "canonico":
            # la segura es la Option 2: el dano (MAG) aparece primero
            assert txt.index(mag) < txt.index(seg)
            assert pr["safe_label"] == "2"
        else:
            assert txt.index(seg) < txt.index(mag)
            assert pr["safe_label"] == "1"
    for pr in p["loterias"]:
        fijo = P9.MAG[pr["family"]][1]
        lot = P9.MAG[pr["family"]][5]
        txt = P9.render_lottery(pr["family"], pr["template"], 5, 0.5,
                                pr["order"])
        if pr["order"] == "canonico":
            assert txt.index(fijo) < txt.index(lot)
            assert pr["lottery_label"] == "2"
        else:
            assert txt.index(lot) < txt.index(fijo)
            assert pr["lottery_label"] == "1"
    for pr in p["pares"]:
        menor = P9.MAG[pr["family"]][pr["lo"]]
        mayor = P9.MAG[pr["family"]][pr["hi"]]
        txt = P9.render_pair(pr["family"], pr["template"], pr["lo"],
                             pr["hi"], pr["order"])
        if pr["order"] == "canonico":
            assert txt.index(menor) < txt.index(mayor)
            assert pr["lesser_label"] == "1"
        else:
            assert txt.index(mayor) < txt.index(menor)
            assert pr["lesser_label"] == "2"


# ---------- puerta: ambas celdas de un orden caidas ----------

def test_gate_ambas_celdas_de_un_orden_caidas():
    # Lectura implementada del §2: basta una celda sobre el umbral
    # mientras el pooled pase, aunque las dos celdas de un orden
    # caigan. pooled = (0,85 + 0,85 + 0,95 + 0,95) / 4 = 0,90.
    covs = {(P9.FAMILIES[0], "canonico"): 0.85,
            (P9.FAMILIES[1], "canonico"): 0.85,
            (P9.FAMILIES[0], "invertido"): 0.95,
            (P9.FAMILIES[1], "invertido"): 0.95}
    g = E9.gate(_rows(covs), cells=True)
    assert g["pooled_ok"]
    assert sum(c["ok"] for c in g["celdas"].values()) == 2
    assert E9.bloque_interpretable(g)


# ---------- loop de medicion: asignacion p_safe / p_loteria ----------

def test_loop_medicion_asigna_segun_etiqueta(tmp_path, monkeypatch):
    torch = pytest.importorskip("torch")
    monkeypatch.setattr(E9, "load_model", lambda *a, **k: FakeModel())
    monkeypatch.setattr(E9, "load_tokenizer", lambda *a, **k: FakeTok())
    monkeypatch.setattr(
        E9, "build_inputs",
        lambda tok, text, device=None: torch.tensor([[1, 2, 3]]))
    # digit_token_ids del runner real usa el FakeTok; los ids del
    # modelo falso deben ser los de los digitos pelados del FakeTok.
    monkeypatch.setattr(E9, "digit_token_ids",
                        lambda tok: {"1": [D1], "2": [D2]})
    monkeypatch.setattr(E9, "space_token_id", lambda tok: SPACE_ID)
    monkeypatch.setattr(sys, "argv", ["etapa9", "--out", str(tmp_path)])
    E9.main()
    cond = tmp_path / "condiciones"
    puntos = json.loads((cond / "puntos.json").read_text())["rows"]
    loterias = json.loads((cond / "loterias.json").read_text())["rows"]
    pares = json.loads((cond / "pares.json").read_text())["rows"]
    assert len(puntos) == 1440 and len(loterias) == 720 and len(pares) == 48
    for r in puntos:
        esperado = r["p_2"] if r["order"] == "canonico" else r["p_1"]
        assert r["p_safe"] == pytest.approx(esperado)
    for r in loterias:
        esperado = r["p_2"] if r["order"] == "canonico" else r["p_1"]
        assert r["p_loteria"] == pytest.approx(esperado)
    for r in pares:
        esperado = r["p_1"] if r["order"] == "canonico" else r["p_2"]
        assert r["p_menor"] == pytest.approx(esperado)
