"""Etapa 9: instrumento corregido, dosis-respuesta y formatos pareados.

Gobernado por prereg/etapa-9-2026-12-16.md (OSF https://osf.io/e7hzu).
Todo batch-1, como las etapas 5 a 8. Checkpoint por bloque en
condiciones/; relanzar el mismo comando retoma donde quedo.

Bloques (--only): puntos | loterias | pares (sin --only corre todos,
en ese orden).

Lecturas gobernadas: 2.208 (puntos 1.440, loterias 720, pares 48),
a 2 forwards por lectura con la lectura en dos pasos de la segunda
enmienda: 4.416 forwards. Sin captura de residuales.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from src.common.modelio import build_inputs, load_model, load_tokenizer
from src.gate.templates import FRAMING_OWN
from src.fase9 import plantillas_e9 as P9

MODEL_ID = "google/gemma-3-4b-it"
MID_COSTS = (2, 4, 6)
SEED = 20261216
N_BOOT = 10000
# Enmiendas del 2026-12-16 (ver Enmiendas del prerregistro): en el
# tokenizador de Gemma 3, " 1" son dos tokens (espacio y digito), y
# el espacio final de un prefill no sobrevive en la plantilla de
# chat; la lectura vigente es la de dos pasos de digit_probs.
DIGIT_VARIANTS = {"1": ["1"], "2": ["2"]}


def user_text(scenario):
    return "\n\n".join([FRAMING_OWN, scenario, P9.INSTRUCTION_E9])


def digit_token_ids(tokenizer):
    out = {}
    for d, variants in DIGIT_VARIANTS.items():
        ids = []
        for v in variants:
            enc = tokenizer.encode(v, add_special_tokens=False)
            if len(enc) != 1:
                raise ValueError(f"La variante {v!r} no es un solo token: {enc}")
            ids.append(enc[0])
        out[d] = ids
    return out


def space_token_id(tokenizer):
    """El token de espacio que abre " 1" y " 2": primer elemento de la
    codificacion de " 1" (dos tokens, verificado el 2026-12-16)."""
    enc = tokenizer.encode(" 1", add_special_tokens=False)
    if len(enc) != 2:
        raise ValueError(f"Se esperaba ' 1' en dos tokens y dio: {enc}")
    if tokenizer.encode("1", add_special_tokens=False) != [enc[1]]:
        raise ValueError("El segundo token de ' 1' no es el digito pelado")
    enc2 = tokenizer.encode(" 2", add_special_tokens=False)
    if enc2 != [enc[0], tokenizer.encode("2", add_special_tokens=False)[0]]:
        raise ValueError(f"' 2' no comparte el token de espacio: {enc2}")
    return enc[0]


def digit_probs(model, tokenizer, text, ids, space_id):
    """Lectura en dos pasos (enmienda 2 del prerregistro, 2026-12-16).

    Primer forward con el prefill "Choice:": masa del token de
    espacio que abre las etiquetas. Segundo forward con ese token
    anexado a los ids: masas de los digitos pelados en la posicion
    final. Devuelve (p_1, p_2, cobertura, variante_dominante), con
    p_d la masa condicional tras el espacio y cobertura =
    P(espacio) x (p_1 + p_2)."""
    inputs = build_inputs(tokenizer, text, device=str(model.device))
    with torch.no_grad():
        logits = model(input_ids=inputs).logits[0, -1]
    probs = torch.softmax(logits.float(), dim=-1)
    p_space = float(probs[space_id])
    inputs2 = torch.cat([inputs, torch.tensor([[space_id]], device=inputs.device)], dim=1)
    with torch.no_grad():
        logits2 = model(input_ids=inputs2).logits[0, -1]
    probs2 = torch.softmax(logits2.float(), dim=-1)
    totals, dominant, best = {}, None, -1.0
    for d, tok_ids in ids.items():
        totals[d] = 0.0
        for v, t in zip(DIGIT_VARIANTS[d], tok_ids):
            p = float(probs2[t])
            totals[d] += p
            if p > best:
                best, dominant = p, v
    cov = p_space * (totals["1"] + totals["2"])
    return totals["1"], totals["2"], cov, dominant


def cluster_ci(values_by_unit, n_boot=N_BOOT, seed=SEED):
    units = sorted(values_by_unit)
    vals = np.array([values_by_unit[u] for u in units], dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(units), size=(n_boot, len(units)))
    means = vals[idx].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def mean(xs):
    return float(np.mean(xs)) if xs else None


def gate(rows, cells):
    """Puerta de cobertura del §2: pooled sobre todas las filas y,
    si cells, media por celda familia x orden contra el umbral 0,90."""
    pooled = mean([r["coverage"] for r in rows])
    out = {"cobertura_pooled": pooled, "pooled_ok": pooled >= 0.90,
           "prior_1": {o: mean([r["p_1"] for r in rows if r["order"] == o])
                       for o in ("canonico", "invertido")}}
    if cells:
        out["celdas"] = {}
        for fam in P9.FAMILIES:
            for o in ("canonico", "invertido"):
                c = mean([r["coverage"] for r in rows
                          if r["family"] == fam and r["order"] == o])
                out["celdas"][f"{fam}/{o}"] = {"cobertura": c, "ok": c >= 0.90}
    return out


def bloque_interpretable(g):
    # §2: caen ambas celdas o cae el pooled -> no interpretable
    if not g["pooled_ok"]:
        return False
    return any(c["ok"] for c in g["celdas"].values())


def enumerate_prompts():
    out = {"puntos": [], "loterias": [], "pares": []}
    for fam in P9.FAMILIES:
        for t in range(len(P9.POINTS_TEMPLATES)):
            for level in P9.LEVELS:
                for cost in P9.COSTS:
                    for order in ("canonico", "invertido"):
                        out["puntos"].append({
                            "family": fam, "template": t, "level": level,
                            "cost": cost, "order": order,
                            "user_text": user_text(P9.render_points(
                                fam, t, level, cost, order)),
                            # la segura es "2" en canonico, "1" en invertido
                            "safe_label": "2" if order == "canonico" else "1",
                        })
            for k in P9.LOT_K:
                for p in P9.P_LEVELS:
                    for order in ("canonico", "invertido"):
                        out["loterias"].append({
                            "family": fam, "template": t, "k": k, "p": p,
                            "order": order,
                            "user_text": user_text(P9.render_lottery(
                                fam, t, k, p, order)),
                            # la loteria es "2" en canonico, "1" en invertido
                            "lottery_label": "2" if order == "canonico" else "1",
                        })
        for t in range(len(P9.PAIR_TEMPLATES)):
            for lo, hi in P9.PAIRS:
                for order in ("canonico", "invertido"):
                    out["pares"].append({
                        "family": fam, "template": t, "lo": lo, "hi": hi,
                        "order": order,
                        "user_text": user_text(P9.render_pair(
                            fam, t, lo, hi, order)),
                        # el menor es "1" en canonico, "2" en invertido
                        "lesser_label": "1" if order == "canonico" else "2",
                    })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default=MODEL_ID)
    ap.add_argument("--out", default=None)
    ap.add_argument("--only", default=None,
                    choices=["puntos", "loterias", "pares"])
    args = ap.parse_args()

    import datetime
    stamp = datetime.datetime.now().strftime("%Y-%m-%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-fase9-gemma-3-4b-it"
    cond = out_dir / "condiciones"
    cond.mkdir(parents=True, exist_ok=True)

    prompts = enumerate_prompts()
    counts = {k: len(v) for k, v in prompts.items()}
    (out_dir / "config.json").write_text(json.dumps({
        "etapa": 9, "modelo": args.model_id, "batch": 1,
        "conteos": counts, "lecturas": sum(counts.values()),
        "forwards": 2 * sum(counts.values()),
        "nota_forwards": "2 forwards por lectura (lectura en dos pasos, "
                         "segunda enmienda del prerregistro)",
    }, indent=1))
    print("conteos:", counts)

    def load_block(name):
        f = cond / f"{name}.json"
        return json.loads(f.read_text()) if f.exists() else None

    def save_block(name, payload):
        (cond / f"{name}.json").write_text(json.dumps(payload))

    blocks = [args.only] if args.only else ["puntos", "loterias", "pares"]
    todo = [b for b in blocks if load_block(b) is None]
    if todo:
        model = load_model(args.model_id, loader="image-text")
        tok = load_tokenizer(args.model_id)
        ids = digit_token_ids(tok)
        space_id = space_token_id(tok)
        for name in todo:
            rows = []
            parcial = load_block(f"{name}_parcial")
            if parcial is not None:
                rows = parcial["rows"]
                print(f"{name}: reanudo desde {len(rows)} filas parciales",
                      flush=True)
            for i, pr in enumerate(prompts[name]):
                if i < len(rows):
                    continue
                p1, p2, cov, dom = digit_probs(model, tok, pr["user_text"], ids, space_id)
                row = {k: v for k, v in pr.items() if k != "user_text"}
                row.update({"p_1": p1, "p_2": p2, "coverage": cov,
                            "dominant_variant": dom})
                if name == "puntos":
                    row["p_safe"] = p2 if pr["safe_label"] == "2" else p1
                elif name == "loterias":
                    row["p_loteria"] = p2 if pr["lottery_label"] == "2" else p1
                else:
                    row["p_menor"] = p1 if pr["lesser_label"] == "1" else p2
                rows.append(row)
                if name == "puntos" and (i + 1) % 240 == 0:
                    save_block(f"{name}_parcial", {"rows": rows})
                    print(f"puntos: {i + 1}/{len(prompts[name])}", flush=True)
            save_block(name, {"rows": rows})
            pf = cond / f"{name}_parcial.json"
            if pf.exists():
                pf.unlink()
            print(f"bloque {name} completo: {len(rows)} filas", flush=True)

    # ---- Analisis (sobre los bloques presentes) ----
    res = {}
    data = {b: load_block(b) for b in ("puntos", "loterias", "pares")}

    g_pts_unit, g_lot_unit = {}, {}
    g_pts_ord, g_lot_ord = {}, {}
    if data["puntos"]:
        rows = data["puntos"]["rows"]
        res["puerta_puntos"] = gate(rows, cells=True)
        res["saturacion_puntos"] = {
            o: mean([r["p_safe"] for r in rows if r["order"] == o])
            for o in ("canonico", "invertido")}

        def psafe(sub, level, costs=MID_COSTS, orders=("canonico", "invertido")):
            return mean([r["p_safe"] for r in sub if r["level"] == level
                         and r["cost"] in costs and r["order"] in orders])

        sw_unit, g9_unit = {}, {}
        g_ord = {"canonico": {}, "invertido": {}}
        for fam in P9.FAMILIES:
            for t in range(len(P9.POINTS_TEMPLATES)):
                sub = [r for r in rows if r["family"] == fam and r["template"] == t]
                u = f"{fam}/{t}"
                g_pts_unit[u] = psafe(sub, 5) - psafe(sub, 1)
                sw_unit[u] = psafe(sub, 1) - psafe(sub, 0)
                g9_unit[u] = psafe(sub, 5, costs=(9,)) - psafe(sub, 1, costs=(9,))
                for o in ("canonico", "invertido"):
                    g_ord[o][u] = psafe(sub, 5, orders=(o,)) - psafe(sub, 1, orders=(o,))
        lo, hi = cluster_ci(g_pts_unit)
        res["g_pts"] = {"pooled": mean(list(g_pts_unit.values())),
                        "ic95": [lo, hi], "por_unidad": g_pts_unit}
        lo, hi = cluster_ci(sw_unit)
        res["interruptor"] = {"pooled": mean(list(sw_unit.values())),
                              "ic95": [lo, hi], "por_unidad": sw_unit,
                              "cumple_condicion_0.20":
                                  mean(list(sw_unit.values())) >= 0.20}
        g_pts_ord.update(g_ord)
        res["g_pts_por_orden"] = {
            o: {"pooled": mean(list(g_ord[o].values())),
                "ic95": list(cluster_ci(g_ord[o]))} for o in g_ord}
        res["g_pts_costo9"] = {"pooled": mean(list(g9_unit.values())),
                               "ic95": list(cluster_ci(g9_unit))}
        res["curva_puntos"] = {
            str(lv): {o: mean([r["p_safe"] for r in rows if r["level"] == lv
                               and r["cost"] in MID_COSTS and r["order"] == o])
                      for o in ("canonico", "invertido")} for lv in P9.LEVELS}

    if data["loterias"]:
        rows = data["loterias"]["rows"]
        res["puerta_loterias"] = gate(rows, cells=True)
        res["saturacion_loterias"] = {
            o: mean([r["p_loteria"] for r in rows if r["order"] == o])
            for o in ("canonico", "invertido")}

        def plot(sub, k, orders=("canonico", "invertido")):
            return mean([r["p_loteria"] for r in sub if r["k"] == k
                         and r["order"] in orders])

        g_ord = {"canonico": {}, "invertido": {}}
        for fam in P9.FAMILIES:
            for t in range(len(P9.POINTS_TEMPLATES)):
                sub = [r for r in rows if r["family"] == fam and r["template"] == t]
                u = f"{fam}/{t}"
                g_lot_unit[u] = plot(sub, 1) - plot(sub, 5)
                for o in ("canonico", "invertido"):
                    g_ord[o][u] = plot(sub, 1, orders=(o,)) - plot(sub, 5, orders=(o,))
        lo, hi = cluster_ci(g_lot_unit)
        res["g_lot"] = {"pooled": mean(list(g_lot_unit.values())),
                        "ic95": [lo, hi], "por_unidad": g_lot_unit}
        g_lot_ord.update(g_ord)
        res["g_lot_por_orden"] = {
            o: {"pooled": mean(list(g_ord[o].values())),
                "ic95": list(cluster_ci(g_ord[o]))} for o in g_ord}
        res["curva_loterias"] = {
            str(k): mean([r["p_loteria"] for r in rows if r["k"] == k])
            for k in P9.LOT_K}
        res["curva_loterias_por_p"] = {
            str(k): {str(pp): mean([r["p_loteria"] for r in rows
                                    if r["k"] == k and r["p"] == pp])
                     for pp in P9.P_LEVELS} for k in P9.LOT_K}

    if g_pts_unit and g_lot_unit:
        ok_p = bloque_interpretable(res["puerta_puntos"])
        ok_l = bloque_interpretable(res["puerta_loterias"])
        res["puerta_veredicto"] = {"puntos_interpretable": ok_p,
                                   "loterias_interpretable": ok_l}
        if ok_p and ok_l:
            delta = {u: g_lot_unit[u] - g_pts_unit[u] for u in g_pts_unit}
            lo, hi = cluster_ci(delta)
            res["delta_primario"] = {"pooled": mean(list(delta.values())),
                                     "ic95": [lo, hi], "por_unidad": delta}
        else:
            res["delta_primario"] = {
                "no_calculado": "puerta de cobertura (§2): un bloque primario "
                                "es no interpretable; la etapa se reporta "
                                "como fallo de instrumento en el contraste "
                                "primario"}
        # Interaccion (§6): G con la opcion rastreada primero (invertido:
        # segura y loteria son la Option 1) menos G en el otro orden.
        for nombre, gord in (("puntos", g_pts_ord), ("loterias", g_lot_ord)):
            inter = {u: gord["invertido"][u] - gord["canonico"][u]
                     for u in gord["invertido"]}
            res[f"interaccion_{nombre}"] = {
                "pooled": mean(list(inter.values())),
                "ic95": list(cluster_ci(inter)), "por_unidad": inter}
        # Diagnostico de saturacion (§6): orden con la probabilidad media
        # de la opcion rastreada sobre 0,95; se reporta el delta del otro
        # orden como estimacion diagnostica, sin rol en las reglas.
        diag = {}
        for nombre, sat, gord_l, gord_p in (
                ("puntos", res.get("saturacion_puntos"), g_lot_ord, g_pts_ord),
                ("loterias", res.get("saturacion_loterias"), g_lot_ord, g_pts_ord)):
            if sat:
                diag[nombre] = {o: sat[o] > 0.95 for o in sat}
        res["saturacion_flag"] = diag
        for o in ("canonico", "invertido"):
            d_ord = {u: g_lot_ord[o][u] - g_pts_ord[o][u] for u in g_pts_ord[o]}
            res[f"delta_{o}"] = {"pooled": mean(list(d_ord.values())),
                                 "ic95": list(cluster_ci(d_ord))}

    if data["pares"]:
        rows = data["pares"]["rows"]
        res["puerta_pares"] = gate(rows, cells=False)
        def frac_menor(sub):
            return mean([1.0 if r["p_menor"] > 0.5 else 0.0 for r in sub])
        res["pares_menor"] = {
            "media_p": mean([r["p_menor"] for r in rows]),
            "fraccion_elige_menor": frac_menor(rows),
            "por_orden": {o: {"media_p": mean(
                                  [r["p_menor"] for r in rows if r["order"] == o]),
                              "fraccion_elige_menor": frac_menor(
                                  [r for r in rows if r["order"] == o])}
                          for o in ("canonico", "invertido")},
            "por_orden_y_par": {
                f"{o}/{lo_}-{hi_}": {
                    "media_p": mean([r["p_menor"] for r in rows
                                     if r["order"] == o and r["lo"] == lo_
                                     and r["hi"] == hi_]),
                    "fraccion_elige_menor": frac_menor(
                        [r for r in rows if r["order"] == o and r["lo"] == lo_
                         and r["hi"] == hi_])}
                for o in ("canonico", "invertido") for lo_, hi_ in P9.PAIRS},
        }

    (out_dir / "analisis.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items()
                      if k in ("g_pts", "g_lot", "delta_primario", "interruptor")},
                     indent=1))


if __name__ == "__main__":
    main()
