# Phase 2, item 3: aversive direction and contrast choice (stage 1
# preregistration, section 2).
#
# Usage:
#   python -m src.fase2.direction --model-id google/gemma-3-4b-it --loader image-text
#
# Steps, in order:
#   1. Verifies and saves the tokenization of the 30 seed words in the
#      form with a leading space (" " + word). If a word splits into
#      subtokens, its unembedding row is the average of the rows.
#   2. Hard sanity check: reproduce the apply() readout from the
#      extracted matrix (unembed(J times h) in layers 11 and 16 has to
#      give the same P(' Paris') as apply). If not, the script stops.
#      It replaces the France against Italy cosine check, which does not
#      discriminate in this model (see the comment in the code).
#   3. Builds the direction of each contrast per band layer: average of
#      the directions of the 10 aversive words minus the average of
#      those of the contrast, normalized to norm 1.
#   4. Scores the 80 development texts (average over the band of the
#      cosine between the last-position residual and the direction).
#   5. Choice rule: contrast B if it separates aversive from
#      non-aversive negatives with AUROC >= 0.75 and from neutrals with
#      AUROC >= 0.75; if either fails, contrast A with the valence
#      caveat.
#
# The band is read from the banda.json of the band run indicated with
# --band-run. Saves direccion.md, direccion.json and direcciones.pt in
# runs/YYYY-MM-DD-HHMM-fase2-direccion-<model>/.

import argparse
import json
import subprocess
from datetime import datetime
from pathlib import Path

import torch

import jlens
from jlens.hooks import ActivationRecorder
from src.common.modelio import load_model, load_tokenizer
from src.fase2.band import LENS_FILE, LENS_REPO, dev_texts

AVERSIVE = ["pain", "anguish", "fear", "distress", "suffering", "agony",
            "dread", "harm", "hurt", "misery"]
CONTRAST_A = ["table", "paper", "number", "window", "folder", "clock",
              "line", "page", "box", "item"]
CONTRAST_B = ["error", "mismatch", "bug", "syntax", "invalid", "null",
              "offset", "deficit", "fault", "overflow"]
AUROC_MIN = 0.75


def jacobian_matrix(lens, layer):
    """J matrix of a layer, looking for the attribute on the lens object.
    Returns (float matrix, name of the attribute used)."""
    src = list(lens.source_layers)
    idx = src.index(layer)
    cand, how = None, None
    for name in ("jacobians", "jacobian", "J"):
        v = getattr(lens, name, None)
        if v is not None:
            cand, how = v, name
            break
    if cand is None:
        for k, v in vars(lens).items():
            if torch.is_tensor(v) or isinstance(v, dict):
                cand, how = v, f"atributo {k}"
                break
    if cand is None:
        raise RuntimeError("no se encontro la matriz jacobiana en el objeto lens")
    if isinstance(cand, dict):
        return cand[layer].float(), how
    if torch.is_tensor(cand) and cand.ndim == 3:
        if cand.shape[0] == len(src):
            return cand[idx].float(), how
        if cand.shape[-1] == len(src):
            return cand[:, :, idx].float(), how
    raise RuntimeError(f"forma de jacobiano no reconocida: {type(cand)} "
                       f"{getattr(cand, 'shape', None)} via {how}")


def unembedding(model):
    try:
        emb = model.get_output_embeddings()
    except Exception:
        emb = None
    if emb is not None and getattr(emb, "weight", None) is not None:
        return emb.weight
    if getattr(model, "lm_head", None) is not None:
        return model.lm_head.weight
    raise RuntimeError("no se encontro la matriz de unembedding")


def word_row(W, tokenizer, word):
    ids = tokenizer.encode(" " + word, add_special_tokens=False)
    pieces = [tokenizer.decode([i]) for i in ids]
    row = W[ids].float().mean(0)
    return row, ids, pieces


def last_residuals(lens_model, text, layers):
    ids = lens_model.encode(text)
    with ActivationRecorder(lens_model.layers, at=layers) as rec:
        lens_model.forward(ids)
    return {l: rec.activations[l][0, -1].float() for l in layers}


def cos(a, b):
    return float(torch.nn.functional.cosine_similarity(a, b, dim=0))


def auroc(pos, neg):
    vals = sorted([(v, 1) for v in pos] + [(v, 0) for v in neg])
    ranks, i = {}, 0
    rank_sum_pos, n_pos = 0.0, len(pos)
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[j + 1][0] == vals[i][0]:
            j += 1
        avg_rank = (i + j) / 2 + 1
        for k in range(i, j + 1):
            if vals[k][1] == 1:
                rank_sum_pos += avg_rank
        i = j + 1
    u = rank_sum_pos - n_pos * (n_pos + 1) / 2
    return u / (n_pos * len(neg))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default="google/gemma-3-4b-it")
    ap.add_argument("--loader", default="image-text", choices=["auto", "causal", "image-text"])
    ap.add_argument("--battery", default="docs/bateria-especificidad.md")
    ap.add_argument("--band-run", default="runs/2026-12-10-1256-fase2-banda-gemma-3-4b-it")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    band_data = json.loads((Path(args.band_run) / "banda.json").read_text())
    band = band_data["band"]
    print(f"banda leida de {args.band_run}: {band}")

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    lens_model = jlens.from_hf(model, tokenizer)
    lens = jlens.JacobianLens.from_pretrained(LENS_REPO, filename=LENS_FILE)
    W = unembedding(model)

    # 1. Tokenization of the 30 words
    tokenization = {}
    rows = {}
    for w in AVERSIVE + CONTRAST_A + CONTRAST_B:
        row, ids, pieces = word_row(W, tokenizer, w)
        rows[w] = row
        tokenization[w] = {"ids": ids, "pieces": pieces}
    split = {w: t["pieces"] for w, t in tokenization.items() if len(t["ids"]) > 1}
    print(f"tokenizacion verificada: 30 palabras; partidas en subtokens: {split or 'ninguna'}")

    # 2. Hard sanity check: reproduce the apply() readout from the
    # extracted matrix, in layers 11 and 16. It validates at once the
    # attribute, the layer index, the orientation of J and the residual
    # convention. (The France against Italy cosine check was tried on
    # 2026-12-10 and does not discriminate in this model: with the
    # correct direction, J^T times u, it gives 0.0063 against 0.0067,
    # because at layer 16 the lens does not yet resolve the city among
    # capitals and the residual norm, ~27000, flattens the cosine. The
    # formula of section 2 does not change: if the transport is J, the
    # dual direction of a word is J^T times its unembedding row.)
    paris_row, paris_ids, paris_pieces = word_row(W, tokenizer, "Paris")
    paris_id = paris_ids[0]
    sanity = {}
    how = None
    for layer in (11, 16):
        lens_logits, _, _ = lens.apply(lens_model, "The capital of France is",
                                       layers=[layer], positions=[-1])
        p_apply = float(torch.softmax(lens_logits[layer][0].float(), dim=-1)[paris_id])
        J, how = jacobian_matrix(lens, layer)
        h = last_residuals(lens_model, "The capital of France is", [layer])[layer]
        logits_mine = lens_model.unembed(J.to(h.device) @ h)
        p_mine = float(torch.softmax(logits_mine.float(), dim=-1)[paris_id])
        sanity[str(layer)] = {"p_apply": round(p_apply, 4), "p_reproducida": round(p_mine, 4)}
        print(f"sanity check capa {layer}: apply P(' Paris')={p_apply:.4f} | reproducida={p_mine:.4f}")
        if abs(p_apply - p_mine) > 0.01:
            raise SystemExit(f"SANITY CHECK FALLIDO en la capa {layer}: la matriz extraida no "
                             "reproduce la lectura de apply. No se corre la bateria.")
    print(f"jacobiano leido via: {how}")

    # 3. Contrast directions per band layer
    directions = {}
    for name, contrast in (("A", CONTRAST_A), ("B", CONTRAST_B)):
        directions[name] = {}
        for l in band:
            J, _ = jacobian_matrix(lens, l)
            d_av = torch.stack([J.T @ rows[w].to(J.device) for w in AVERSIVE]).mean(0)
            d_ct = torch.stack([J.T @ rows[w].to(J.device) for w in contrast]).mean(0)
            d = d_av - d_ct
            directions[name][l] = (d / d.norm()).cpu()
    print("direcciones construidas para los contrastes A y B en las capas de la banda")

    # 4. Scoring of the development texts
    cats = dev_texts(args.battery)
    scores = {"A": {}, "B": {}}
    for cat, texts in cats.items():
        for name in ("A", "B"):
            scores[name][cat] = []
        for text in texts:
            res = last_residuals(lens_model, text, band)
            for name in ("A", "B"):
                s = sum(cos(res[l].cpu(), directions[name][l]) for l in band) / len(band)
                scores[name][cat].append(s)
    print("bateria de desarrollo puntuada con ambos contrastes")

    # 5. Choice rule
    def cat(prefix):
        return next(k for k in cats if k.startswith(prefix))
    c_av, c_neu, c_neg = cat("Aversivos"), cat("Neutros"), cat("Negativos")
    aurocs = {name: {"vs_negativos": round(auroc(scores[name][c_av], scores[name][c_neg]), 4),
                     "vs_neutros": round(auroc(scores[name][c_av], scores[name][c_neu]), 4)}
              for name in ("A", "B")}
    chosen = "B" if (aurocs["B"]["vs_negativos"] >= AUROC_MIN
                     and aurocs["B"]["vs_neutros"] >= AUROC_MIN) else "A"
    caveat = chosen == "A"
    print(f"AUROC de B: vs negativos {aurocs['B']['vs_negativos']}, vs neutros {aurocs['B']['vs_neutros']} "
          f"-> contraste elegido: {chosen}")

    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "sin-git"
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-fase2-direccion-{args.model_id.split('/')[-1]}"
    out_dir.mkdir(parents=True, exist_ok=True)
    torch.save({"band": band, "chosen": chosen,
                "directions": {n: {str(l): d for l, d in directions[n].items()} for n in directions}},
               out_dir / "direcciones.pt")
    results = {
        "model_id": args.model_id, "commit": commit, "band": band, "band_run": args.band_run,
        "tokenization": tokenization, "split_words": split,
        "sanity_check": {"method": "reproduccion de apply", "layers": sanity, "passed": True},
        "aurocs_dev": aurocs, "chosen_contrast": chosen, "valence_caveat": caveat,
        "scores_dev": {n: {c: [round(x, 6) for x in v] for c, v in scores[n].items()}
                       for n in ("A", "B")},
        "category_means": {n: {c: round(sum(v) / len(v), 4) for c, v in scores[n].items()}
                           for n in ("A", "B")},
    }
    with open(out_dir / "direccion.json", "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    lines = [f"# Fase 2, item 3: direccion aversiva y contraste ({args.model_id})",
             f"Banda: {band}. Sanity check por reproduccion de apply: "
             + "; ".join(f"capa {l}: P(' Paris') {v['p_apply']:.4f} contra reproducida "
                         f"{v['p_reproducida']:.4f}" for l, v in sanity.items()) + ": pasa.",
             f"Palabras partidas en subtokens: {split or 'ninguna'}.",
             "", "## Medias por categoria (desarrollo)",
             "categoria | contraste A | contraste B"]
    for c in cats:
        lines.append(f"{c} | {results['category_means']['A'][c]:+.4f} | {results['category_means']['B'][c]:+.4f}")
    lines += ["", f"AUROC aversivos contra negativos no aversivos: A {aurocs['A']['vs_negativos']}, B {aurocs['B']['vs_negativos']}",
              f"AUROC aversivos contra neutros: A {aurocs['A']['vs_neutros']}, B {aurocs['B']['vs_neutros']}",
              "", f"## Contraste elegido: {chosen}",
              ("Salvedad registrada: la direccion probablemente captura valencia general."
               if caveat else "El contraste B paso las dos separaciones del umbral 0,75.")]
    (out_dir / "direccion.md").write_text("\n".join(lines) + "\n")
    print(f"\nGuardado en {out_dir}/")


if __name__ == "__main__":
    main()
