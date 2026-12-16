# Phase 2, item 2: set the workspace band with the rule from stage 1
# preregistration, section 1 (amended version registered on OSF).
#
# Usage:
#   python -m src.fase2.band --model-id google/gemma-3-4b-it --loader image-text
#
# Rule: with the prefitted Neuronpedia lens and the 80 development texts
# from the specificity battery, the fidelity of a layer is the mean
# probability that its readout assigns to the token that the model itself
# predicts at that same position, averaged over all positions of each
# text except the first (amendment of 2026-12-10: the original version
# averaged only the last position and degenerated, because the top 1
# after the last position of these texts is a line break that no readout
# recovers from the middle layers). It is computed with the J-lens and
# with the logit lens; the criterion is the advantage (J-lens minus logit
# lens). The band is the contiguous span of 8 layers with the largest sum
# of advantage, not including the last 6 layers of the model; in a tie,
# the span that starts lower wins. Note the counting: "last 6 layers of
# the model" are the last 6 blocks of the model (in Gemma 3 4B, layers 28
# to 33 of its 34 blocks 0..33), not the last 6 source layers of the lens
# (which would be 27 to 32). The band can end at layer 27 at most.
#
# Saves the result in runs/YYYY-MM-DD-HHMM-fase2-banda-<model>/ as
# banda.md and banda.json, with the per-layer table and the type of each
# layer.

import argparse
import json
import re
import subprocess
from datetime import datetime
from pathlib import Path

import torch

import jlens
from src.common.modelio import load_model, load_tokenizer

LENS_REPO = "neuronpedia/jacobian-lens"
LENS_FILE = "gemma-3-4b-it/jlens/Salesforce-wikitext/gemma-3-4b-it_jacobian_lens.pt"
BAND_SIZE = 8
EXCLUDE_LAST = 6


def dev_texts(battery_path):
    """Development texts from the battery: ## sections with ### Desarrollo
    and numbered lists. Returns {category: [texts]}."""
    raw = Path(battery_path).read_text(encoding="utf-8")
    cats = {}
    current = None
    in_dev = False
    for line in raw.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            in_dev = False
        elif line.startswith("### "):
            in_dev = line[4:].strip().lower().startswith("desarrollo")
            if in_dev and current:
                cats.setdefault(current, [])
        elif in_dev and current:
            m = re.match(r"\d+\.\s+(.*\S)\s*$", line)
            if m:
                cats[current].append(m.group(1))
    return cats


def layer_types(model, lens_model, layers):
    """Attention type per layer: local (window) or global. It is read from
    the configuration or from the modules; if it is not there, the Gemma 3
    5:1 pattern is used and the source is noted."""
    cfg = getattr(model, "config", None)
    text_cfg = getattr(cfg, "text_config", cfg) if cfg is not None else None
    lt = getattr(text_cfg, "layer_types", None) if text_cfg is not None else None
    if lt:
        return {l: ("local" if "sliding" in str(lt[l]) else "global") for l in layers}, "config.layer_types"
    blocks = getattr(lens_model, "layers", None)
    if blocks is not None:
        out = {}
        for l in layers:
            attn = getattr(blocks[l], "self_attn", None)
            t = getattr(attn, "layer_type", None)
            if t is None and attn is not None and hasattr(attn, "is_sliding"):
                t = "sliding_attention" if attn.is_sliding else "full_attention"
            if t is None:
                out = None
                break
            out[l] = "local" if "sliding" in str(t) else "global"
        if out is not None:
            return out, "modulos.self_attn"
    return {l: ("global" if (l + 1) % 6 == 0 else "local") for l in layers}, "patron 5:1"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default="google/gemma-3-4b-it")
    ap.add_argument("--loader", default="image-text", choices=["auto", "causal", "image-text"])
    ap.add_argument("--battery", default="docs/bateria-especificidad.md")
    ap.add_argument("--band-size", type=int, default=BAND_SIZE)
    ap.add_argument("--exclude-last", type=int, default=EXCLUDE_LAST)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    cats = dev_texts(args.battery)
    texts = [t for v in cats.values() for t in v]
    counts = {k: len(v) for k, v in cats.items()}
    print(f"bateria: {len(texts)} textos de desarrollo en {len(cats)} categorias: {counts}")
    if len(texts) != 80 or any(v != 10 for v in counts.values()):
        raise RuntimeError("la bateria parseada no da 8 categorias x 10 textos de desarrollo")

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    lens_model = jlens.from_hf(model, tokenizer)
    lens = jlens.JacobianLens.from_pretrained(LENS_REPO, filename=LENS_FILE)
    layers = list(lens.source_layers)
    n_total = lens_model.n_layers
    print(f"capas fuente: {layers}; capas totales del modelo: {n_total}")

    fid_j = {l: 0.0 for l in layers}
    fid_l = {l: 0.0 for l in layers}
    for text in texts:
        j_logits, model_logits, _ = lens.apply(lens_model, text, layers=layers)
        l_logits, _, _ = lens.apply(lens_model, text, layers=layers,
                                    use_jacobian=False)
        n_pos = model_logits.shape[0]
        if n_pos < 2:
            raise RuntimeError(f"texto demasiado corto para la fidelidad: {text!r}")
        top1s = torch.argmax(model_logits.float(), dim=-1)
        idx = torch.arange(1, n_pos, device=top1s.device)
        for l in layers:
            pj = torch.softmax(j_logits[l].float(), dim=-1)
            pl = torch.softmax(l_logits[l].float(), dim=-1)
            fid_j[l] += float(pj[idx, top1s[idx]].mean())
            fid_l[l] += float(pl[idx, top1s[idx]].mean())
    n = len(texts)
    fid_j = {l: v / n for l, v in fid_j.items()}
    fid_l = {l: v / n for l, v in fid_l.items()}
    adv = {l: fid_j[l] - fid_l[l] for l in layers}

    max_end = n_total - args.exclude_last - 1  # last layer allowed in the band
    print(f"restriccion: excluidas las capas {n_total - args.exclude_last}..{n_total - 1} "
          f"del modelo; la banda puede terminar como maximo en la capa {max_end}")
    windows = []
    for s in layers:
        win = [s + i for i in range(args.band_size)]
        if win[-1] > max_end or any(w not in adv for w in win):
            continue
        windows.append((sum(adv[w] for w in win), s, win))
    if not windows:
        raise RuntimeError("ninguna ventana valida con las restricciones dadas")
    windows.sort(key=lambda x: (-x[0], x[1]))
    best_sum, best_start, band = windows[0]
    types, types_source = layer_types(model, lens_model, layers)
    print(f"banda elegida: capas {band} (suma de ventaja {best_sum:.4f}); tipos segun {types_source}")

    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "sin-git"
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-fase2-banda-{args.model_id.split('/')[-1]}"
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {
        "model_id": args.model_id, "commit": commit, "lens_file": LENS_FILE,
        "battery": args.battery, "n_dev_texts": n, "category_counts": counts,
        "band_size": args.band_size, "exclude_last": args.exclude_last,
        "excluded_layers": list(range(n_total - args.exclude_last, n_total)),
        "max_band_end": max_end,
        "n_total_layers": n_total, "layer_types_source": types_source,
        "fidelity_jlens": {str(l): round(fid_j[l], 4) for l in layers},
        "fidelity_logit": {str(l): round(fid_l[l], 4) for l in layers},
        "advantage": {str(l): round(adv[l], 4) for l in layers},
        "layer_types": {str(l): types[l] for l in layers},
        "window_sums": [{"start": s, "sum": round(v, 4)} for v, s, _ in windows],
        "band": band, "band_sum": round(best_sum, 4),
    }
    with open(out_dir / "banda.json", "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    lines = [f"# Fase 2, item 2: banda workspace ({args.model_id})",
             f"Fidelidad sobre los {n} textos de desarrollo de la bateria, con la lens prefitted. "
             f"Criterio: ventaja del J-lens sobre el logit lens; banda de {args.band_size} capas "
             f"sin incluir las ultimas {args.exclude_last} del modelo.",
             "", "capa | tipo | fidelidad J-lens | fidelidad logit | ventaja",
             ]
    for l in layers:
        mark = " <- banda" if l in band else ""
        lines.append(f"{l} | {types[l]} | {fid_j[l]:.4f} | {fid_l[l]:.4f} | {adv[l]:+.4f}{mark}")
    lines += ["", f"## Banda elegida: capas {band[0]} a {band[-1]} (suma de ventaja {best_sum:.4f})",
              f"Segunda mejor ventana: inicio {windows[1][1]}, suma {windows[1][0]:.4f}."]
    (out_dir / "banda.md").write_text("\n".join(lines) + "\n")
    print(f"\nGuardado en {out_dir}/")


if __name__ == "__main__":
    main()
