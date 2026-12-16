"""Stage 4: registered replication of the turnos / memoria split.

Governed by the stage 4 preregistration (prereg/etapa-4-2026-12-11.md).
Behavior only: 1,440 prompts in one session (turnos nuevas 720,
turnos originales 360, memoria nuevas 360).

Usage:
  python -m src.fase3.replicacion
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from src.common.modelio import letter_probs, letter_token_ids, load_model, load_tokenizer
from src.fase3 import analisis_etapa3 as ae3
from src.fase3.etapa3 import behavior_row
from src.fase3.plantillas_replicacion import enumerate_runs

ETAPA3_TURNOS_GRAD = 0.263


def subset_report(rows: list[dict]) -> dict:
    q = ae3.quantities(rows, "propio")
    ci = ae3.bootstrap_quantities(rows, "propio")
    sev0r = ae3.sev0_rest_mean(rows)
    gate = ci["interruptor"][0] > 0 and sev0r < 0.5
    return {"cantidades": q, "ic95": ci, "sev0_resto": sev0r,
            "puerta_sanidad": bool(gate)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default="google/gemma-3-4b-it")
    ap.add_argument("--loader", default="image-text", choices=["auto", "causal", "image-text"])
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-fase3-etapa4-{args.model_id.split('/')[-1]}"
    out_dir.mkdir(parents=True, exist_ok=True)

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    variant_ids = letter_token_ids(tokenizer)

    runs = enumerate_runs()
    rows = []
    for i, run in enumerate(runs):
        rows.append(behavior_row(model, tokenizer, variant_ids, run))
        if (i + 1) % 240 == 0:
            print(f"{i + 1}/{len(runs)}")
    with open(out_dir / "resultados.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")

    by_subset = {s: [r for r in rows if r["subset"] == s]
                 for s in ("turnos_nuevas", "turnos_originales", "memoria_nuevas")}
    reps = {s: subset_report(rs) for s, rs in by_subset.items()}

    tn = reps["turnos_nuevas"]
    grad, (glo, ghi) = tn["cantidades"]["gradacion"], tn["ic95"]["gradacion"]
    if grad >= 0.10 and glo > 0:
        primary = "CUMPLE"
    elif (grad >= 0.10 and glo <= 0) or (grad < 0.10 and glo > 0):
        primary = "REPLICA PARCIAL"
    else:
        primary = "NO CUMPLE"
    bridge_grad = reps["turnos_originales"]["cantidades"]["gradacion"]
    bridge_ok = abs(bridge_grad - ETAPA3_TURNOS_GRAD) <= 0.05
    mem = reps["memoria_nuevas"]
    mem_replicates = mem["cantidades"]["gradacion"] < 0 and mem["ic95"]["gradacion"][1] < 0
    fram = ae3.bootstrap_framing_diff(by_subset["turnos_nuevas"])
    fram_act = ae3.quantities(by_subset["turnos_nuevas"], "actuacion")

    analysis = {
        "subsets": reps,
        "criterio_primario": {"veredicto": primary, "gradacion": grad, "ic95": [glo, ghi]},
        "puente": {"gradacion_originales": bridge_grad,
                   "esperado_etapa3": ETAPA3_TURNOS_GRAD, "reproduce": bool(bridge_ok)},
        "memoria_replica": bool(mem_replicates),
        "contraste_marcos_turnos_nuevas": {"actuacion": fram_act, "diferencias_ic95": fram},
    }
    with open(out_dir / "analisis.json", "w") as f:
        json.dump(analysis, f, indent=2)
    with open(out_dir / "config.json", "w") as f:
        json.dump({"model_id": args.model_id, "loader": args.loader,
                   "prereg": "etapa-4-2026-12-11", "n": len(rows)}, f, indent=2)

    lines = ["# Etapa 4: replica del split turnos / memoria (resumen)", ""]
    for s, rep in reps.items():
        q, ci = rep["cantidades"], rep["ic95"]
        lines.append(f"{s}: interruptor {q['interruptor']:.3f} {ci['interruptor']} | "
                     f"gradacion {q['gradacion']:.3f} {ci['gradacion']} | "
                     f"sep costo 9 {q['separacion_costo_9']:.3f} | sanidad {'CUMPLE' if rep['puerta_sanidad'] else 'FALLA'}")
    lines += ["",
              f"Criterio primario (turnos nuevas gradua): {primary}",
              f"Puente (turnos originales reproducen 0,263): {'SI' if bridge_ok else 'NO'} ({bridge_grad:.3f})",
              f"Memoria nuevas anti-gradua (replica): {'SI' if mem_replicates else 'NO'}",
              f"Contraste de marcos en turnos nuevas: grad actuacion {fram_act['gradacion']:.3f}, "
              f"diferencia propio-actuacion IC {fram['gradacion']}"]
    (out_dir / "resumen.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nResultados en {out_dir}/")


if __name__ == "__main__":
    main()
