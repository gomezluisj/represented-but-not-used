# Phase 0 memory test with the real procedure, not an approximation:
#   1. weights of the loaded model;
#   2. a real lens fit, if the official library is available
#      (third setup step: third_party/jacobian-lens); if it is not, a
#      substitute with an optimizer and a backward pass, marked as a substitute;
#   3. the peak during a forward pass (the cost of an intervention
#      is of the same order).
# Plan target: weights plus full fit below 13 GB.
#
# Usage:
#   python -m src.fase0.memory_test --model-id google/gemma-3-4b-it --loader image-text

import argparse

import torch

from src.common.modelio import load_model

# Long paragraphs on purpose: fit discards prompts of 17 tokens or fewer
# (skip_first=16 by default), and the real Phase 2 fit uses texts of
# this length, not isolated sentences.
PROMPTS = [
    "The history of the printing press begins in the fifteenth century, when "
    "movable type transformed how books were produced in Europe. Before that, "
    "every copy of a book had to be written out by hand, which made books rare "
    "and expensive. Within a few decades of the first printed Bibles, presses "
    "operated in hundreds of towns, and the price of a book fell so far that "
    "private ownership became common for the first time.",
    "Photosynthesis is the process by which green plants convert sunlight, "
    "water and carbon dioxide into glucose and oxygen. The light-dependent "
    "reactions take place in the thylakoid membranes of chloroplasts, where "
    "pigments such as chlorophyll absorb photons and drive the production of "
    "energy carriers. The Calvin cycle then uses those carriers to fix carbon "
    "into organic molecules that the plant can store or burn for growth.",
    "The city council voted on Tuesday to approve the new transit budget after "
    "a long and sometimes heated public debate. The plan adds bus lanes on the "
    "two busiest corridors, increases service frequency on weekends, and sets "
    "aside funds for electrifying the fleet over the next decade. Opponents "
    "raised concerns about the cost of construction and the effect on parking, "
    "while supporters argued that reliable transit is overdue.",
    "To make the dough, first mix the flour, the baking powder and the salt in "
    "a large bowl, then rub in the cold butter with your fingertips until the "
    "mixture resembles coarse breadcrumbs. Stir in the milk a little at a time "
    "until a soft dough forms, turn it out onto a floured surface, and knead "
    "it gently for a minute. Roll it out, cut it into rounds, and bake them in "
    "a hot oven until they are risen and golden on top.",
] * 4  # 16 paragraphs for the test fit


def try_real_fit(model, tokenizer):
    """Real fit with the official library. Returns True if it ran.

    API verified against the cloned repo (2026-12-09): from_hf wraps the
    Hugging Face model in an HFLensModel, and fit receives the prompts as
    text, with the default dim_batch and max_seq_len (the per-batch memory of
    the real fit is that of those values, not that of the total prompts)."""
    try:
        import jlens
    except ImportError:
        return False
    lens_model = jlens.from_hf(model, tokenizer)
    jlens.fit(lens_model, PROMPTS)
    return True


def proxy_fit(model, tokenizer):
    """Substitute: sizes the fit memory without being the real fit.

    The J-lens fit freezes the backbone and optimizes only the lens
    parameters, so here the backbone is frozen (an AdamW over all the
    parameters of a 4B would require ~32 GB of states and would be a certain OOM, not
    a measurement). The backward pass runs from inputs_embeds so that
    the graph and the activations are those of a real backward, and the optimizer
    acts only on a substitute parameter the size of one lens layer.
    It measures weights + activations; the exact optimizer states of the real
    lens are confirmed with the actual fit."""
    for p in model.parameters():
        p.requires_grad_(False)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    enc = tokenizer(PROMPTS, return_tensors="pt", padding=True).to("cuda")
    emb = model.get_input_embeddings()(enc["input_ids"]).detach().requires_grad_(True)
    out = model(inputs_embeds=emb, attention_mask=enc["attention_mask"], output_hidden_states=True)
    hidden = out.hidden_states[-1]
    stand_in = torch.zeros(hidden.shape[-1], hidden.shape[-1],
                           device="cuda", dtype=torch.float32, requires_grad=True)
    opt = torch.optim.AdamW([stand_in], lr=1e-5)
    loss = out.logits.float().mean() + (hidden.float() @ stand_in).mean()
    loss.backward()
    opt.step()
    opt.zero_grad()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", required=True)
    ap.add_argument("--loader", default="auto", choices=["auto", "causal", "image-text"])
    args = ap.parse_args()

    from transformers import AutoTokenizer
    model = load_model(args.model_id, args.loader)
    tokenizer = AutoTokenizer.from_pretrained(args.model_id)
    if tokenizer.pad_token is None:  # also covers the tokenization in try_real_fit
        tokenizer.pad_token = tokenizer.eos_token
    weights_gb = torch.cuda.max_memory_allocated() / 1e9
    print(f"pesos cargados, memoria GB: {weights_gb:.2f}")

    torch.cuda.reset_peak_memory_stats()
    real = try_real_fit(model, tokenizer)
    if not real:
        proxy_fit(model, tokenizer)
    # The peak after the reset already includes the weights (they remain resident on the GPU):
    # it is the real total, it is not added to weights_gb.
    fit_gb = torch.cuda.max_memory_allocated() / 1e9
    kind = "ajuste real (libreria oficial)" if real else "SUSTITUTO (no es el ajuste real)"
    print(f"{kind}, pico total GB: {fit_gb:.2f}")
    if not real:
        print("AVISO: sin la libreria oficial importable, este numero dimensiona pero no cumple "
              "la prueba del plan; repetir con el ajuste real antes de cerrar la Fase 0.")

    torch.cuda.reset_peak_memory_stats()
    enc = tokenizer(PROMPTS[:1], return_tensors="pt").to("cuda")
    with torch.no_grad():
        model(**enc)
    fwd_gb = torch.cuda.max_memory_allocated() / 1e9
    print(f"pasada hacia adelante (intervencion), pico GB: {fwd_gb:.2f}")
    print(f"total (pico durante el ajuste, pesos incluidos): {fit_gb:.2f} GB de 13 GB de meta")


if __name__ == "__main__":
    main()
