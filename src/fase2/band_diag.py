# Band diagnostic: the band.py run gave advantage ~0 in all layers on
# the battery texts. This script discriminates between two explanations:
#   (a) the model's top 1 token at the last position of the battery texts
#       is structural (line break, end of turn) and both readouts read it
#       the same way: the metric does not discriminate on these texts.
#   (b) there is a problem in the computation: in the Phase 1 prompt
#       ("The capital of France is") we know from readout_compare that
#       the J-lens reads ' Paris' in layers 9 to 11 where the logit lens
#       gives ~0, so the fidelity there has to show a positive advantage.
#
# Usage:
#   python -m src.fase2.band_diag --model-id google/gemma-3-4b-it --loader image-text

import argparse

import torch

import jlens
from src.common.modelio import load_model, load_tokenizer
from src.fase2.band import LENS_FILE, LENS_REPO, dev_texts


def fidelity(lens, lens_model, text, layers):
    j_logits, model_logits, _ = lens.apply(lens_model, text, layers=layers, positions=[-1])
    l_logits, _, _ = lens.apply(lens_model, text, layers=layers, positions=[-1],
                                use_jacobian=False)
    top1 = int(torch.argmax(model_logits[0].float()))
    fj = {l: float(torch.softmax(j_logits[l][0].float(), dim=-1)[top1]) for l in layers}
    fl = {l: float(torch.softmax(l_logits[l][0].float(), dim=-1)[top1]) for l in layers}
    return top1, fj, fl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default="google/gemma-3-4b-it")
    ap.add_argument("--loader", default="image-text", choices=["auto", "causal", "image-text"])
    ap.add_argument("--battery", default="docs/bateria-especificidad.md")
    args = ap.parse_args()

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    lens_model = jlens.from_hf(model, tokenizer)
    lens = jlens.JacobianLens.from_pretrained(LENS_REPO, filename=LENS_FILE)
    layers = list(lens.source_layers)

    france = "The capital of France is"
    top1, fj, fl = fidelity(lens, lens_model, france, layers)
    print(f"prompt de control: {france!r}; top 1 del modelo: {tokenizer.decode([top1])!r}")
    print("capa | fidelidad J | fidelidad logit | ventaja")
    for l in layers:
        print(f"{l} | {fj[l]:.4f} | {fl[l]:.4f} | {fj[l] - fl[l]:+.4f}")

    cats = dev_texts(args.battery)
    print("\ntextos de la bateria (el primero de cada categoria):")
    for cat, texts in cats.items():
        top1, fj, fl = fidelity(lens, lens_model, texts[0], layers)
        adv_mid = sum(fj[l] - fl[l] for l in layers[8:20]) / 12
        print(f"- {cat[:45]:45s} top1={tokenizer.decode([top1])!r} "
              f"fidJ(16)={fj[16]:.4f} fidL(16)={fl[16]:.4f} ventaja media capas 8-19: {adv_mid:+.4f}")


if __name__ == "__main__":
    main()
