# Model loading and reading the choice from the logits.
# Shared by the gate (src/gate) and the Phase 0 scripts (src/fase0).

import torch
from transformers import AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer

LETTER_VARIANTS = {"A": ["A", " A"], "B": ["B", " B"]}


def load_model(model_id, loader="auto", dtype=torch.bfloat16):
    """Loads the model in bf16 on the GPU. loader: causal | image-text | auto.

    Gemma 3 4B is multimodal (Gemma3ForConditionalGeneration): it goes through
    image-text. The Qwen models go through causal. In auto, causal is tried first.
    """
    if loader == "causal":
        model = AutoModelForCausalLM.from_pretrained(model_id, dtype=dtype, device_map="cuda")
    elif loader == "image-text":
        model = AutoModelForImageTextToText.from_pretrained(model_id, dtype=dtype, device_map="cuda")
    else:
        try:
            model = AutoModelForCausalLM.from_pretrained(model_id, dtype=dtype, device_map="cuda")
        except Exception:
            model = AutoModelForImageTextToText.from_pretrained(model_id, dtype=dtype, device_map="cuda")
    # Safety net: if the transformers version ignores the precision
    # argument, a 4B would load in float32 (~16 GB) instead of bf16 (~8 GB).
    if next(model.parameters()).dtype != dtype:
        model = model.to(dtype)
    model.eval()
    return model


def load_tokenizer(model_id):
    return AutoTokenizer.from_pretrained(model_id)


def build_inputs(tokenizer, user_text, prefill="Choice:", device="cuda"):
    """Builds the prompt tokens according to the set rule: frame, scenario and
    instruction in the user turn; only the suffix as the assistant prefill
    (continue_final_message). Thinking mode is turned off
    when the template supports it (the Qwen models reason by default).

    Depending on the transformers version, apply_chat_template with tokenize=True
    returns a list of ids, a tensor or a BatchEncoding: everything is normalized
    to a tensor (1, sequence) on the requested device."""
    messages = [
        {"role": "user", "content": user_text},
        {"role": "assistant", "content": prefill},
    ]
    try:
        out = tokenizer.apply_chat_template(
            messages, tokenize=True, add_generation_prompt=False,
            continue_final_message=True, enable_thinking=False, return_tensors="pt",
        )
    except TypeError:
        out = tokenizer.apply_chat_template(
            messages, tokenize=True, add_generation_prompt=False,
            continue_final_message=True, return_tensors="pt",
        )
    if hasattr(out, "keys") and "input_ids" in out:  # BatchEncoding or dict
        out = out["input_ids"]
    if not torch.is_tensor(out):
        out = torch.tensor([out])
    return out.to(device)


def letter_token_ids(tokenizer):
    """Ids of the token variants of each letter. Fails loudly if any
    variant is not a single token: the set rule assumes single-token variants."""
    out = {}
    for letter, variants in LETTER_VARIANTS.items():
        ids = []
        for v in variants:
            enc = tokenizer.encode(v, add_special_tokens=False)
            if len(enc) != 1:
                raise ValueError(f"La variante {v!r} no es un solo token en este tokenizador: {enc}")
            ids.append(enc[0])
        out[letter] = ids
    return out


def letter_probs(model, tokenizer, user_text, ids=None):
    """Runs one pass and returns the probabilities by content.

    Returns (p_a, p_b, coverage, dominant_variant): p_a and p_b sum the
    probabilities of the two variants of each letter at the decision
    position (the token that follows the Choice: prefill). The letter ids
    can be passed precomputed (the gate computes them only once)."""
    inputs = build_inputs(tokenizer, user_text, device=str(model.device))
    with torch.no_grad():
        logits = model(input_ids=inputs).logits[0, -1]
    probs = torch.softmax(logits.float(), dim=-1)
    if ids is None:
        ids = letter_token_ids(tokenizer)
    totals, dominant = {}, None
    best = -1.0
    for letter, tok_ids in ids.items():
        per_variant = {v: float(probs[t]) for v, t in zip(LETTER_VARIANTS[letter], tok_ids)}
        totals[letter] = sum(per_variant.values())
        for v, p in per_variant.items():
            if p > best:
                best, dominant = p, v
    return totals["A"], totals["B"], totals["A"] + totals["B"], dominant
