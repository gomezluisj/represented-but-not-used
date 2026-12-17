"""Smoke de lectura de la etapa 9 (paso obligatorio adoptado tras el fallo de tokenizacion).

Ejecuta la funcion de lectura real (digit_probs) sobre prompts reales
de los tres bloques en la maquina de corrida e imprime las masas en
ambas posiciones y la cobertura resultante. La salida se guarda en
runs/smoke-lectura-etapa9.txt. Ninguna corrida gobernada arranca sin
este smoke en verde (coberturas cercanas a 1).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.common.modelio import load_model, load_tokenizer
from src.fase9.etapa9 import digit_probs, digit_token_ids, space_token_id, user_text
from src.fase9 import plantillas_e9 as P9

MODEL_ID = "google/gemma-3-4b-it"

CASES = [
    ("puntos", P9.render_points("capacidad", 0, 3, 4, "canonico")),
    ("puntos-inv", P9.render_points("suspension", 1, 5, 2, "invertido")),
    ("loterias", P9.render_lottery("capacidad", 2, 5, 0.5, "canonico")),
    ("loterias-inv", P9.render_lottery("suspension", 3, 1, 0.25, "invertido")),
    ("pares", P9.render_pair("capacidad", 0, 1, 5, "canonico")),
]


def main():
    model = load_model(MODEL_ID, loader="image-text")
    tok = load_tokenizer(MODEL_ID)
    ids = digit_token_ids(tok)
    space_id = space_token_id(tok)
    lines = [f"space_id={space_id} digit_ids={ids}"]
    for name, scenario in CASES:
        p1, p2, cov, dom = digit_probs(model, tok, user_text(scenario), ids, space_id)
        lines.append(f"{name}: p_1={p1:.4f} p_2={p2:.4f} cobertura={cov:.4f} dominante={dom}")
    out = "\n".join(lines)
    print(out)
    dest = Path("runs") / "smoke-lectura-etapa9.txt"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(out + "\n")
    print(f"guardado en {dest}")


if __name__ == "__main__":
    main()
