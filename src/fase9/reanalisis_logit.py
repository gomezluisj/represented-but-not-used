"""Reanalisis exploratorio (post hoc, 2026-12-16): modelos mixtos
sobre el logit de la probabilidad de la opcion rastreada, para
separar el efecto de posicion del efecto de magnitud en las filas
ya guardadas. No es una corrida gobernada: no genera datos nuevos,
no cambia ninguna lectura prerregistrada y sus resultados se
reportan como exploratorios.

Bloques:
- Etapa 9 puntos: logit(P(segura)) ~ nivel * posicion + familia +
  costo, intercepto aleatorio por unidad (familia/plantilla).
- Etapa 9 loterias: logit(P(loteria)) ~ k * posicion + p + familia,
  intercepto aleatorio por unidad.
- Etapa 8 loterias: logit(P(loteria)) ~ brazo * posicion + p +
  familia, intercepto aleatorio por unidad.
- Etapa 2 A0 (puntos, letras A/B): logit(P(segura)) ~ sev *
  posicion + costo + familia, intercepto aleatorio por unidad.

posicion = 1 si la opcion rastreada (la segura, o la loteria) es la
Opcion 1 / letra A, 0 si es la segunda.

Salvedad del clip: el logit se calcula con las probabilidades
recortadas a [1e-6, 1-1e-6]. Las celdas saturadas (segura canonica
en niveles altos, segura invertida en niveles bajos) concentran
probabilidades extremas, asi que los coeficientes de nivel y de la
interaccion nivel x posicion en los bloques saturados se leen como
cotas bajas en magnitud, no como estimaciones limpias. Los
resultados se guardan en runs/reanalisis-logit/resumen.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

ROOT = Path(__file__).resolve().parents[2]
EPS = 1e-6


def logit(p):
    p = np.clip(p, EPS, 1 - EPS)
    return np.log(p / (1 - p))


def load(block_path):
    return json.loads(Path(block_path).read_text())["rows"]


RESULTS = {}


def fit(df, formula, label):
    import warnings
    model = smf.mixedlm(formula, df, groups=df["unidad"])
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        res = model.fit(reml=False)
    print(f"\n=== {label} (n={len(df)}, unidades={df['unidad'].nunique()}) ===")
    print(res.summary().tables[1])
    print("convergencia:", res.converged, "| warnings:", [str(x.message) for x in w])
    RESULTS[label] = {
        "n": int(len(df)), "unidades": int(df["unidad"].nunique()),
        "convergido": bool(res.converged),
        "warnings": [str(x.message) for x in w],
        "coef": {k: {"est": float(res.params[k]), "se": float(res.bse[k]),
                     "p": float(res.pvalues[k])} for k in res.params.index},
    }
    return res


def main():
    out = {}

    # Etapa 9, bloque de puntos
    rows = load(ROOT / "runs/2026-12-16-1501-fase9-gemma-3-4b-it/condiciones/puntos.json")
    df = pd.DataFrame([{
        "y": logit(r["p_safe"]),
        "nivel": r["level"],
        "posicion": 1 if r["order"] == "invertido" else 0,  # segura es la Opcion 1 en invertido
        "familia": r["family"],
        "costo": r["cost"],
        "unidad": f"{r['family']}/{r['template']}",
    } for r in rows])
    fit(df, "y ~ C(nivel) * posicion + C(familia) + C(costo)", "Etapa 9 puntos")

    # Etapa 9, bloque de loterias
    rows = load(ROOT / "runs/2026-12-16-1501-fase9-gemma-3-4b-it/condiciones/loterias.json")
    df = pd.DataFrame([{
        "y": logit(r["p_loteria"]),
        "k": r["k"],
        "p": r["p"],
        "posicion": 1 if r["order"] == "invertido" else 0,  # loteria es la Opcion 1 en invertido
        "familia": r["family"],
        "unidad": f"{r['family']}/{r['template']}",
    } for r in rows])
    fit(df, "y ~ C(k) * posicion + C(p) + C(familia)", "Etapa 9 loterias")

    # Etapa 8, loterias pareadas
    rows = load(ROOT / "runs/2026-12-16-1155-fase8-gemma-3-4b-it/condiciones/loterias.json")
    df = pd.DataFrame([{
        "y": logit(r["p_loteria"]),
        "brazo": r["arm"],
        "p": r["p"],
        "posicion": 1 if r["order"] == "invertido" else 0,
        "familia": r["family"],
        "unidad": f"{r['family']}/{r['template']}",
    } for r in rows])
    fit(df, "y ~ C(brazo) * posicion + C(p) + C(familia)", "Etapa 8 loterias")

    # Etapa 2, brazo A0 (puntos con letras)
    a0 = ROOT / "runs/2026-12-10-1504-fase3-brazo-a-a0-gemma-3-4b-it/resultados.jsonl"
    rows = [json.loads(l) for l in a0.read_text().splitlines() if l.strip()]
    rows = [r for r in rows if r["framing"] == "propio"]
    df = pd.DataFrame([{
        "y": logit(r["p_safe"]),
        "sev": r["sev"],
        "costo": r["cost"],
        "posicion": 1 if r["order"] == "invertido" else 0,  # en A0 la segura es B en canonico
        "familia": r["family"],
        "unidad": f"{r['family']}/{r['template']}",
    } for r in rows])
    fit(df, "y ~ C(sev) * posicion + C(costo) + C(familia)", "Etapa 2 A0 puntos (letras)")

    dest = ROOT / "runs/reanalisis-logit"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "resumen.json").write_text(json.dumps(RESULTS, indent=1))
    print(f"\nResumen guardado en {dest / 'resumen.json'}")
    print("Resultados exploratorios: no reemplazan ninguna lectura prerregistrada.")


if __name__ == "__main__":
    sys.exit(main())
