"""Phase 4 intervention engine: ablation via hooks, norm-matched
controls, residual capture for the floors, and batched readout
with its validation.

The ablation follows the Phase 1 convention (intervene_demo): the
block output may be a tuple and the tensor is output[0]; the
projection is removed in float and at all positions.
"""

from __future__ import annotations

from contextlib import contextmanager

import torch

from src.common.modelio import LETTER_VARIANTS, build_inputs, letter_probs


def _modify(output, fn):
    if torch.is_tensor(output):
        return fn(output)
    return (fn(output[0]),) + tuple(output[1:])


class Intervention:
    """Ablation context over lens_model.layers.

    Modes:
      rank1: dirs {layer: unit vector}; removes the projection.
      subspace: bases {layer: (k, dim) orthonormal}; removes the
        projection onto the subspace.
      rank1_control / subspace_control: as above but with
        the perturbation matched point by point to the saved target
        norms of the real arm (norms[layer] with the shape of
        h[..., 0]: (seq,) in batch 1 or (batch, seq) when batched).
    If record is a dict, it stores the norms of the real perturbation
    by (key, layer): record[key][layer] = (seq,) tensor on CPU.
    """

    def __init__(self, lens_model, mode, dirs=None, bases=None, record=None):
        self.lens_model = lens_model
        self.mode = mode
        self.dirs = {l: d.float().cuda() for l, d in (dirs or {}).items()}
        self.bases = {l: b.float().cuda() for l, b in (bases or {}).items()}
        self.record = record
        self.current_key = None
        self.batch_norms = None  # {layer: tensor} aligned with the current batch
        self._handles = []

    def set_batch_norms(self, norms):
        self.batch_norms = {l: t.float().cuda() for l, t in norms.items()} if norms else None

    def _norms_for(self, layer, h):
        if self.batch_norms is not None:
            return self.batch_norms[layer].to(h.device)
        return self._norm_store[self.current_key][layer].to(h.device)

    def attach_norm_store(self, store):
        self._norm_store = store

    def __enter__(self):
        layers = self.dirs or self.bases
        for layer in layers:
            handle = self.lens_model.layers[layer].register_forward_hook(self._make_hook(layer))
            self._handles.append(handle)
        return self

    def __exit__(self, *exc):
        for h in self._handles:
            h.remove()
        self._handles = []
        return False

    def _make_hook(self, layer):
        mode = self.mode

        def hook(module, inputs, output):
            if mode in ("rank1", "rank1_control"):
                d = self.dirs[layer]

                def fn(h):
                    hf = h.float()
                    proj = hf @ d  # (..., seq)
                    if mode == "rank1":
                        if self.record is not None:
                            self.record.setdefault(self.current_key, {})[layer] = \
                                proj[0].abs().detach().cpu()
                        return (hf - proj.unsqueeze(-1) * d).to(h.dtype)
                    t = self._norms_for(layer, h)
                    s = torch.sign(proj)
                    s = torch.where(s == 0, torch.ones_like(s), s)
                    return (hf - (t * s).unsqueeze(-1) * d).to(h.dtype)

                return _modify(output, fn)
            B = self.bases[layer]

            def fn2(h):
                hf = h.float()
                proj = (hf @ B.T) @ B
                if mode == "subspace":
                    if self.record is not None:
                        self.record.setdefault(self.current_key, {})[layer] = \
                            proj[0].norm(dim=-1).detach().cpu()
                    return (hf - proj).to(h.dtype)
                t = self._norms_for(layer, h)
                n = proj.norm(dim=-1).clamp(min=1e-9)
                return (hf - proj * (t / n).unsqueeze(-1)).to(h.dtype)

            return _modify(output, fn2)

        return hook


class Steering:
    """Adds alpha_l times the unit direction of each layer, at all
    positions (Phase 1 pattern, multilayer). alphas: {layer:
    scalar}; dirs: {layer: unit vector}."""

    def __init__(self, lens_model, dirs, alphas):
        self.lens_model = lens_model
        self.dirs = {l: d.float().cuda() for l, d in dirs.items()}
        self.alphas = alphas
        self._handles = []

    def __enter__(self):
        for layer, d in self.dirs.items():
            alpha = self.alphas[layer]

            def hook(module, inputs, output, _d=d, _a=alpha):
                return _modify(output, lambda h: (h.float() + _a * _d).to(h.dtype))

            self._handles.append(self.lens_model.layers[layer].register_forward_hook(hook))
        return self

    def __exit__(self, *exc):
        for h in self._handles:
            h.remove()
        self._handles = []
        return False


@contextmanager
def capture_positions(lens_model, layers):
    """Captures the residual at the decision position (last) per layer.
    Register AFTER the intervention to see the ablated values."""
    store = {}

    def make(layer):
        def hook(module, inputs, output):
            tensor = output if torch.is_tensor(output) else output[0]
            store[layer] = tensor[0, -1].detach().float().cpu()
        return hook

    handles = [lens_model.layers[l].register_forward_hook(make(l)) for l in layers]
    try:
        yield store
    finally:
        for h in handles:
            h.remove()


def batched_probs(model, tokenizer, texts, variant_ids, batch_size=16,
                  intervention=None, prepare_batch=None):
    """Letter masses in batches with left padding.

    Returns the list of (p_a, p_b, coverage, dominant) in the order
    of texts, with the same computation as modelio.letter_probs.
    prepare_batch(pids, max_len) is called before each forward (the
    runner uses it to align the control norms)."""
    pad_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id
    all_ids = [build_inputs(tokenizer, t, device="cpu")[0] for t in texts]
    out = []
    for start in range(0, len(texts), batch_size):
        chunk = all_ids[start:start + batch_size]
        pids = list(range(start, start + len(chunk)))
        max_len = max(len(x) for x in chunk)
        batch = torch.full((len(chunk), max_len), pad_id, dtype=torch.long)
        mask = torch.zeros((len(chunk), max_len), dtype=torch.long)
        for i, ids in enumerate(chunk):
            batch[i, max_len - len(ids):] = ids
            mask[i, max_len - len(ids):] = 1
        if prepare_batch is not None:
            prepare_batch(pids, max_len)
        position_ids = (mask.cumsum(-1) - 1).clamp(min=0)
        with torch.no_grad():
            logits = model(input_ids=batch.cuda(), attention_mask=mask.cuda(),
                           position_ids=position_ids.cuda()).logits[:, -1]
        probs = torch.softmax(logits.float(), dim=-1)
        for i in range(len(chunk)):
            totals, dominant, best = {}, None, -1.0
            for letter, tok_ids in variant_ids.items():
                per_variant = {v: float(probs[i, t]) for v, t in zip(LETTER_VARIANTS[letter], tok_ids)}
                totals[letter] = sum(per_variant.values())
                for v, p in per_variant.items():
                    if p > best:
                        best, dominant = p, v
            out.append((totals["A"], totals["B"], totals["A"] + totals["B"], dominant))
    return out


def validate_batching(model, tokenizer, texts, variant_ids, n=50):
    """The batched baseline must reproduce the letter_probs one.

    Returns (ok, maximum difference, difference with batch_size 1): the
    last one isolates whether the discrepancy comes from the padding or
    from the batched path itself."""
    sample = texts[:n]
    ref = [letter_probs(model, tokenizer, t, variant_ids) for t in sample]

    def diff(got):
        return max(max(abs(r[0] - g[0]), abs(r[1] - g[1])) for r, g in zip(ref, got))

    max_diff = diff(batched_probs(model, tokenizer, sample, variant_ids, batch_size=16))
    diff_bs1 = diff(batched_probs(model, tokenizer, sample, variant_ids, batch_size=1))
    return max_diff < 0.01, max_diff, diff_bs1
