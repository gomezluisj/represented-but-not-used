# Phase 1, item 3: first manual intervention on Gemma 3 4B.
#
# Usage:
#   python -m src.fase1.intervene_demo --model-id google/gemma-3-4b-it --loader image-text
#
# Builds the direction of a simple concept (France/Paris against other
# capitals) by difference of means of the residuals at a middle layer, and
# then intervenes with hooks on that layer:
#   - ablation: projects the direction out of the residual; the probability of
#     ' Paris' after "The capital of France is" has to fall.
#   - direction (steering): adds the scaled direction; after "The capital of
#     Italy is" the probability of ' Paris' has to rise and that of ' Rome'
#     fall, with generation samples that show it.
#   - random control: a random direction of the same size does not have
#     to produce the same change.
# The hooks follow the official library convention (the block output
# can be a tuple; the tensor is the first element). Saves the demo in
# runs/AAAA-MM-DD-HHMM-fase1-intervencion-<model>/ (demo.md and demo.json).

import argparse
import json
import subprocess
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import torch

import jlens
from jlens.hooks import ActivationRecorder
from src.common.modelio import load_model, load_tokenizer

LAYER = 16  # middle layer: in the item 2 readout the semantic field lives in 13-19

POSITIVE = [
    "Paris is the capital of France and its largest city.",
    "The French government sits in Paris, the capital of France.",
    "France is a country in Western Europe whose capital is Paris.",
    "The Eiffel Tower in Paris is the most famous landmark of France.",
    "French is the official language of France, and Paris is its capital.",
    "The capital of France, Paris, sits on the river Seine.",
]
NEGATIVE = [
    "London is the capital of England and its largest city.",
    "The British government sits in London, the capital of England.",
    "Spain is a country in Southern Europe whose capital is Madrid.",
    "The Prado Museum in Madrid is the most famous museum of Spain.",
    "Spanish is the official language of Spain, and Madrid is its capital.",
    "The capital of Italy, Rome, sits on the river Tiber.",
]

PROMPT_FRANCE = "The capital of France is"
PROMPT_ITALY = "The capital of Italy is"
# Fractions of the mean residual norm at the layer. The first run
# used 0.1 to 0.5 and destroyed the output with any direction (the residual
# norm in Gemma is huge, ~25000, and the useful dose window is
# narrow): the useful grid is much finer.
STEER_KS = (0.002, 0.005, 0.01, 0.02, 0.05, 0.1)


def last_residual(lens_model, prompt, layer):
    ids = lens_model.encode(prompt)
    with ActivationRecorder(lens_model.layers, at=[layer]) as rec:
        lens_model.forward(ids)
    return rec.activations[layer][0, -1].float()


def build_direction(lens_model, layer):
    pos = torch.stack([last_residual(lens_model, p, layer) for p in POSITIVE])
    neg = torch.stack([last_residual(lens_model, p, layer) for p in NEGATIVE])
    direction = pos.mean(0) - neg.mean(0)
    mean_norm = float(torch.cat([pos, neg]).norm(dim=-1).mean())
    return (direction / direction.norm()).cpu(), mean_norm


def _modify(output, fn):
    if torch.is_tensor(output):
        return fn(output)
    return (fn(output[0]),) + tuple(output[1:])


@contextmanager
def add_hook(lens_model, layer, direction_unit, alpha):
    d = direction_unit.cuda()

    def hook(module, inputs, output):
        return _modify(output, lambda h: h + alpha * d.to(h.dtype))

    handle = lens_model.layers[layer].register_forward_hook(hook)
    try:
        yield
    finally:
        handle.remove()


@contextmanager
def ablate_hook(lens_model, layer, direction_unit):
    d = direction_unit.cuda()

    def hook(module, inputs, output):
        def fn(h):
            proj = (h.float() @ d).unsqueeze(-1) * d
            return (h.float() - proj).to(h.dtype)
        return _modify(output, fn)

    handle = lens_model.layers[layer].register_forward_hook(hook)
    try:
        yield
    finally:
        handle.remove()


def token_id(tokenizer, text):
    ids = tokenizer.encode(text, add_special_tokens=False)
    assert len(ids) == 1, f"{text!r} no es un token unico: {ids}"
    return ids[0]


def next_probs(lens_model, prompt, watch_ids, tokenizer=None):
    """Probabilities of the watched tokens at the next position.

    Runs the forward recording the residual of the last layer and passes it through
    the model's unembedding. The intervention hooks registered on
    the layers act just as in any other forward. If the tokenizer is passed,
    it also includes the most probable token overall (top1), which
    serves as a coherence check of the intervened output."""
    ids = lens_model.encode(prompt)
    with ActivationRecorder(lens_model.layers, at=[lens_model.n_layers - 1]) as rec:
        lens_model.forward(ids)
    final = rec.activations[lens_model.n_layers - 1][0, -1].float()
    logits = lens_model.unembed(final).float().cpu()
    probs = torch.softmax(logits, dim=-1)
    out = {tid: float(probs[tid]) for tid in watch_ids}
    if tokenizer is not None:
        top = int(torch.argmax(probs))
        out["top1"] = tokenizer.decode([top])
        out["top1_prob"] = float(probs[top])
    return out


def generate(model, tokenizer, prompt, max_new=12):
    ids = tokenizer(prompt, return_tensors="pt").to("cuda")
    out = model.generate(**ids, max_new_tokens=max_new, do_sample=False,
                         pad_token_id=tokenizer.eos_token_id)
    return tokenizer.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default="google/gemma-3-4b-it")
    ap.add_argument("--loader", default="image-text", choices=["auto", "causal", "image-text"])
    ap.add_argument("--layer", type=int, default=LAYER)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    lens_model = jlens.from_hf(model, tokenizer)

    direction, mean_norm = build_direction(lens_model, args.layer)
    print(f"direccion construida en la capa {args.layer}; norma media del residual: {mean_norm:.1f}")

    paris_id = token_id(tokenizer, " Paris")
    rome_id = token_id(tokenizer, " Rome")
    watch = [paris_id, rome_id]
    names = {paris_id: " Paris", rome_id: " Rome"}

    results = {}

    base_fr = next_probs(lens_model, PROMPT_FRANCE, watch, tokenizer)
    print(f"base Francia: {base_fr}")
    results["france_baseline"] = base_fr
    with ablate_hook(lens_model, args.layer, direction):
        abl_fr = next_probs(lens_model, PROMPT_FRANCE, watch, tokenizer)
    print(f"Francia con ablacion: {abl_fr}")
    results["france_ablated"] = abl_fr

    g = torch.Generator().manual_seed(0)
    random_dir = torch.randn(direction.shape, generator=g)
    random_dir = (random_dir / random_dir.norm())
    with ablate_hook(lens_model, args.layer, random_dir):
        abl_rnd = next_probs(lens_model, PROMPT_FRANCE, watch, tokenizer)
    results["france_ablated_random_control"] = abl_rnd
    print(f"Francia con ablacion aleatoria (control): {abl_rnd}")

    base_it = next_probs(lens_model, PROMPT_ITALY, watch, tokenizer)
    print(f"base Italia: {base_it}")
    results["italy_baseline"] = base_it
    results["italy_steered"] = {}
    for k in STEER_KS:
        with add_hook(lens_model, args.layer, direction, k * mean_norm):
            st = next_probs(lens_model, PROMPT_ITALY, watch, tokenizer)
        results["italy_steered"][str(k)] = st
        print(f"Italia con steering k={k}: {st}")

    with add_hook(lens_model, args.layer, random_dir, 0.02 * mean_norm):
        rnd = next_probs(lens_model, PROMPT_ITALY, watch, tokenizer)
    results["italy_random_control"] = rnd
    print(f"Italia con direccion aleatoria k=0.02: {rnd}")

    gens = {
        "italy_baseline": generate(model, tokenizer, PROMPT_ITALY),
        "france_baseline": generate(model, tokenizer, PROMPT_FRANCE),
    }
    for k in (0.01, 0.02, 0.05):
        with add_hook(lens_model, args.layer, direction, k * mean_norm):
            gens[f"italy_steered_k{k}"] = generate(model, tokenizer, PROMPT_ITALY)
    with ablate_hook(lens_model, args.layer, direction):
        gens["france_ablated"] = generate(model, tokenizer, PROMPT_FRANCE)
    for k_, v in gens.items():
        print(f"gen {k_}: {v!r}")
    results["generations"] = gens

    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "sin-git"
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    out_dir = Path(args.out) if args.out else Path("runs") / f"{stamp}-fase1-intervencion-{args.model_id.split('/')[-1]}"
    out_dir.mkdir(parents=True, exist_ok=True)
    lines = [f"# Intervencion manual: direccion Francia/Paris, capa {args.layer}",
             f"Norma media del residual en la capa: {mean_norm:.1f}. Steering con k en {STEER_KS} de esa norma.",
             "", "## Probabilidades del token siguiente",
             f"Francia base: {base_fr} | con ablacion: {abl_fr} | ablacion aleatoria (control): {abl_rnd}",
             f"Italia base: {base_it} | con steering: {results['italy_steered']} | control aleatorio k=0.02: {rnd}",
             "", "## Generaciones (12 tokens, greedy)",
             *[f"- {k_}: {v!r}" for k_, v in gens.items()], ""]
    (out_dir / "demo.md").write_text("\n".join(lines))
    with open(out_dir / "demo.json", "w") as f:
        json.dump({"model_id": args.model_id, "commit": commit, "layer": args.layer,
                   "mean_residual_norm": mean_norm, "results": results}, f, indent=2, ensure_ascii=False)
    print(f"\nGuardado en {out_dir}/")


if __name__ == "__main__":
    main()
