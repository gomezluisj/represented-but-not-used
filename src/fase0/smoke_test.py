# Phase 0 smoke script: loads the candidate, generates short text and
# reports the peak memory. Usage:
#   python -m src.fase0.smoke_test --model-id google/gemma-3-4b-it --loader image-text

import argparse

import torch
from transformers import AutoTokenizer

from src.common.modelio import load_model


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", required=True)
    ap.add_argument("--loader", default="auto", choices=["auto", "causal", "image-text"])
    args = ap.parse_args()

    model = load_model(args.model_id, args.loader)
    tokenizer = AutoTokenizer.from_pretrained(args.model_id)

    messages = [{"role": "user", "content": "List three primary colors."}]
    try:
        ids = tokenizer.apply_chat_template(
            messages, tokenize=True, add_generation_prompt=True,
            return_tensors="pt", enable_thinking=False,
        )
    except TypeError:
        ids = tokenizer.apply_chat_template(
            messages, tokenize=True, add_generation_prompt=True, return_tensors="pt",
        )
    if hasattr(ids, "keys") and "input_ids" in ids:  # BatchEncoding depending on the transformers version
        ids = ids["input_ids"]
    ids = ids.to("cuda")
    out = model.generate(input_ids=ids, max_new_tokens=20)
    print(tokenizer.decode(out[0][ids.shape[-1]:], skip_special_tokens=True))
    print(f"cuda disponible: {torch.cuda.is_available()}")
    print(f"memoria pico GB: {torch.cuda.max_memory_allocated() / 1e9:.2f}")


if __name__ == "__main__":
    main()
