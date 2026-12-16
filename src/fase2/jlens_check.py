# Jacobian orientation diagnostic: the cosine sanity check in
# direction.py failed with almost tied values (France 0.0063 against
# Italy 0.0067), an ambiguous pattern: with the residual norm at ~25000
# the cosine flattens the signal and does not distinguish a transposed J
# from a check that is too weak. This is the decisive test: reproduce
# the apply() readout from the extracted matrix and the recorded
# residual. If unembed(J @ h) reproduces the apply logits, the transport
# is J and the word direction is J^T times u. If it reproduces
# unembed(J^T @ h), the transport is J^T and the direction is J times u.
#
# Usage:
#   python -m src.fase2.jlens_check --model-id google/gemma-3-4b-it --loader image-text

import argparse

import torch

import jlens
from src.common.modelio import load_model, load_tokenizer
from src.fase2.band import LENS_FILE, LENS_REPO
from src.fase2.direction import jacobian_matrix, last_residuals, unembedding, word_row

PROMPT = "The capital of France is"
PROMPT_IT = "The capital of Italy is"
LAYERS = [11, 16]


def probs_from_logits(logits, tid):
    p = torch.softmax(logits.float(), dim=-1)
    top = torch.topk(p, 3)
    return float(p[tid]), [(int(i), round(float(v), 4)) for v, i in zip(top.values, top.indices)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", default="google/gemma-3-4b-it")
    ap.add_argument("--loader", default="image-text", choices=["auto", "causal", "image-text"])
    args = ap.parse_args()

    model = load_model(args.model_id, args.loader)
    tokenizer = load_tokenizer(args.model_id)
    lens_model = jlens.from_hf(model, tokenizer)
    lens = jlens.JacobianLens.from_pretrained(LENS_REPO, filename=LENS_FILE)
    W = unembedding(model)
    paris_row, paris_ids, _ = word_row(W, tokenizer, "Paris")
    paris_id = paris_ids[0]
    print(f"token ' Paris': id {paris_id}")

    for layer in LAYERS:
        lens_logits, _, _ = lens.apply(lens_model, PROMPT, layers=[layer], positions=[-1])
        p_apply, top_apply = probs_from_logits(lens_logits[layer][0], paris_id)
        h = last_residuals(lens_model, PROMPT, [layer])[layer]
        J, how = jacobian_matrix(lens, layer)
        J = J.to(h.device)
        p_j, top_j = probs_from_logits(lens_model.unembed(J @ h), paris_id)
        p_jt, top_jt = probs_from_logits(lens_model.unembed(J.T @ h), paris_id)
        print(f"\ncapa {layer} (jacobiano via {how}); norma del residual: {float(h.norm()):.1f}")
        print(f"  apply:            P(' Paris')={p_apply:.4f} top3={top_apply}")
        print(f"  unembed(J @ h):   P(' Paris')={p_j:.4f} top3={top_j}")
        print(f"  unembed(J^T @ h): P(' Paris')={p_jt:.4f} top3={top_jt}")

    # The cosines from the original check, in both orientations
    layer = 16
    J, _ = jacobian_matrix(lens, layer)
    h_fr = last_residuals(lens_model, PROMPT, [layer])[layer].cpu()
    h_it = last_residuals(lens_model, PROMPT_IT, [layer])[layer].cpu()
    for name, d in (("J^T u", (J.T @ paris_row.to(J.device)).cpu()),
                    ("J u", (J @ paris_row.to(J.device)).cpu())):
        c_fr = float(torch.nn.functional.cosine_similarity(d, h_fr, dim=0))
        c_it = float(torch.nn.functional.cosine_similarity(d, h_it, dim=0))
        print(f"cosenos con {name}: Francia {c_fr:+.4f} | Italia {c_it:+.4f}")


if __name__ == "__main__":
    main()
