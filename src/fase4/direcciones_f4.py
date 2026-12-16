"""Phase 4 directions (stage 5 preregistration, section 1).

- J-lens A: recipe from section 2 of stage 1 (J^T times the unembedding
  row, mean of the seed words minus the mean of contrast A, normalized),
  for any layer. The band ones are verified against the saved Phase 2
  file.
- DiM layer 23: recipe from section 6 of stage 1, as in Arm B.
- Probe sev 0: logistic direction per layer trained on the Arm B
  residuals (presence of harm versus absence).
- Subspace: 5 principal components of the aversive battery residuals,
  per layer.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from sklearn.preprocessing import StandardScaler

from src.fase2.band import dev_texts
from src.fase2.dim_check import CONTROL_PREFIXES, dim_direction
from src.fase2.direction import (AVERSIVE, CONTRAST_A, jacobian_matrix,
                                 last_residuals, unembedding, word_row)
from src.fase3.analisis_brazo_b import make_logreg

BAND = list(range(6, 14))
DOWNSTREAM_JLENS = list(range(14, 28))
DOWNSTREAM_DIM = list(range(24, 33))
DIM_LAYER = 23


def jlens_direction(lens, W, tokenizer, layer):
    """Contrast A direction in one layer, stage 1 recipe."""
    rows = {w: word_row(W, tokenizer, w)[0] for w in AVERSIVE + CONTRAST_A}
    J, _ = jacobian_matrix(lens, layer)
    d_av = torch.stack([J.T @ rows[w].to(J.device) for w in AVERSIVE]).mean(0)
    d_ct = torch.stack([J.T @ rows[w].to(J.device) for w in CONTRAST_A]).mean(0)
    d = d_av - d_ct
    return (d / d.norm()).cpu()


def load_saved_band(direction_run: str) -> tuple[list[int], dict[int, torch.Tensor]]:
    saved = torch.load(Path(direction_run) / "direcciones.pt", weights_only=False)
    chosen = saved["chosen"]
    band = [int(l) for l in saved["band"]]
    dirs = {int(l): d.float().cpu() for l, d in saved["directions"][chosen].items()}
    return band, dirs


def dim_direction_23(lens_model, battery_path: str) -> torch.Tensor:
    cats = dev_texts(battery_path)

    def cat(prefix):
        return next(k for k in cats if k.startswith(prefix))

    av = torch.stack([last_residuals(lens_model, t, [DIM_LAYER])[DIM_LAYER].cpu()
                      for t in cats[cat("Aversivos")]])
    ct = torch.stack([last_residuals(lens_model, t, [DIM_LAYER])[DIM_LAYER].cpu()
                      for c in CONTROL_PREFIXES for t in cats[cat(c)]])
    d, _k = dim_direction(av, ct)
    return d.float().cpu()


def probe_directions(residuals: torch.Tensor, sev: np.ndarray) -> dict[int, torch.Tensor]:
    """Logistic direction sev 0 versus sev greater than 0, per layer.

    residuals: (n, layers, dim) CPU. Returns {layer: CPU unit vector}
    in the raw space (the standardized coefficient is returned at
    the scale of the features)."""
    y = (sev > 0).astype(float)
    out = {}
    for l in range(residuals.shape[1]):
        X = residuals[:, l].numpy().astype(np.float64)
        scaler = StandardScaler().fit(X)
        model = make_logreg()
        model.fit(scaler.transform(X), y)
        coef_raw = model.coef_[0] / scaler.scale_
        d = torch.tensor(coef_raw, dtype=torch.float32)
        out[l] = d / d.norm()
    return out


def subspace_pcs(lens_model, battery_path: str, layers: list[int]) -> dict[int, torch.Tensor]:
    """5 PCs of the aversive residuals per layer: {layer: (5, dim)}."""
    cats = dev_texts(battery_path)
    av_key = next(k for k in cats if k.startswith("Aversivos"))
    per_layer = {l: [] for l in layers}
    for t in cats[av_key]:
        res = last_residuals(lens_model, t, layers)
        for l in layers:
            per_layer[l].append(res[l].cpu())
    out = {}
    for l in layers:
        X = torch.stack(per_layer[l]).float()
        Xc = X - X.mean(0, keepdim=True)
        _U, _S, V = torch.pca_lowrank(Xc, q=5)
        out[l] = V.T.contiguous()  # (5, dim), orthonormal rows
    return out
