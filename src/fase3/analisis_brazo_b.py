"""Analysis of Arm B (stage 2 preregistration, section 3): probes per layer.

Functions over numpy arrays. Per layer: linear probes with
cross-validation grouped by template (GroupKFold, 5 folds,
groups = the 12 templates), features standardized within each
fold. Metrics over out-of-fold predictions. Intervals by
bootstrap over the 12 templates (10,000 resamples, seed 0).

Problems: binary sev 1 versus sev 2 (the graded contrast of the
criterion), 3-class multinomial and binary sev 0 versus the rest
(descriptive), and cost regression (Spearman).
"""

from __future__ import annotations

import inspect

import numpy as np
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import balanced_accuracy_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler

N_SPLITS = 5
SEED = 0


def make_logreg() -> LogisticRegression:
    """The preregistration fixes C = 1.0. In scikit-learn 1.10+ C is
    deprecated and in 1.14 it is removed; alpha = 1/C = 1.0 is the same
    model. The parameter supported by the installed version is used."""
    if "alpha" in inspect.signature(LogisticRegression).parameters:
        return LogisticRegression(alpha=1.0, max_iter=1000)
    return LogisticRegression(C=1.0, max_iter=1000)


def _oof_predictions(X: np.ndarray, y: np.ndarray, groups: np.ndarray,
                     make_model, mask: np.ndarray | None = None) -> np.ndarray:
    """Out-of-fold predictions. mask limits the problem to a
    subset of examples (the folds are defined over the whole set)."""
    idx_all = np.arange(len(y)) if mask is None else np.where(mask)[0]
    allowed = set(idx_all.tolist())
    pred = np.full(len(y), np.nan, dtype=float)
    gkf = GroupKFold(n_splits=N_SPLITS)
    dummy = np.zeros(len(y))
    for train_full, test_full in gkf.split(dummy, dummy, groups):
        train = np.array([i for i in train_full if i in allowed])
        test = np.array([i for i in test_full if i in allowed])
        if len(train) == 0 or len(test) == 0:
            continue
        scaler = StandardScaler().fit(X[train])
        model = make_model()
        model.fit(scaler.transform(X[train]), y[train])
        pred[test] = model.predict(scaler.transform(X[test]))
    return pred


def probe_layer(X: np.ndarray, y_sev: np.ndarray, y_cost: np.ndarray,
                groups: np.ndarray) -> dict:
    """Metrics for one layer with its out-of-fold predictions."""
    out: dict = {}
    mask12 = np.isin(y_sev, [1, 2])
    pred12 = _oof_predictions(X, (y_sev == 2).astype(float), groups,
                              make_logreg,
                              mask=mask12)
    out["sev12_ba"] = float(balanced_accuracy_score(y_sev[mask12] == 2, pred12[mask12] == 1.0))
    out["oof_sev12"] = (y_sev[mask12] == 2, pred12[mask12], groups[mask12])

    pred3 = _oof_predictions(X, y_sev.astype(float), groups,
                             make_logreg)
    out["sev3_ba"] = float(balanced_accuracy_score(y_sev, pred3))
    out["oof_sev3"] = (y_sev, pred3, groups)

    pred0 = _oof_predictions(X, (y_sev > 0).astype(float), groups,
                             make_logreg)
    out["sev0_ba"] = float(balanced_accuracy_score(y_sev > 0, pred0 == 1.0))
    out["oof_sev0"] = (y_sev > 0, pred0, groups)

    pred_cost = _oof_predictions(X, y_cost.astype(float), groups,
                                 lambda: Ridge(alpha=1.0))
    out["cost_spearman"] = float(spearmanr(y_cost, pred_cost).statistic)
    out["oof_cost"] = (y_cost, pred_cost, groups)
    return out


def cross_family_sev12(X: np.ndarray, y_sev: np.ndarray,
                       families: np.ndarray, templates: np.ndarray) -> dict:
    """Cross-family generalization (exploratory): trains the
    sev 1 versus sev 2 probe on one family and evaluates it on the other.
    Returns {(training_family, test_family): (ba, y_true, pred, groups)}
    with groups = the template of each test example."""
    mask = np.isin(y_sev, [1, 2])
    fams = sorted(np.unique(families).tolist())
    out = {}
    for f_train in fams:
        for f_test in fams:
            if f_train == f_test:
                continue
            tr = mask & (families == f_train)
            te = mask & (families == f_test)
            scaler = StandardScaler().fit(X[tr])
            model = make_logreg()
            model.fit(scaler.transform(X[tr]), (y_sev[tr] == 2).astype(float))
            pred = model.predict(scaler.transform(X[te]))
            yt = (y_sev[te] == 2)
            ba = float(balanced_accuracy_score(yt, pred == 1.0))
            out[(f_train, f_test)] = (ba, yt, pred, templates[te])
    return out


def bootstrap_ci(y_true: np.ndarray, values: np.ndarray, groups: np.ndarray,
                 metric, n_boot: int = 10000, seed: int = SEED) -> tuple[float, float]:
    """95% CI resampling the templates (groups) with replacement."""
    uniq = np.unique(groups)
    by_group = {g: np.where(groups == g)[0] for g in uniq}
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        picked = rng.choice(uniq, size=len(uniq), replace=True)
        idx = np.concatenate([by_group[g] for g in picked])
        v = metric(y_true[idx], values[idx])
        if v is not None and np.isfinite(v):
            vals.append(v)
    vals = np.sort(np.array(vals))
    return float(vals[int(0.025 * len(vals))]), float(vals[int(0.975 * len(vals))])


def ba_metric(y_true_bool: np.ndarray, pred_bool: np.ndarray) -> float:
    """Balanced accuracy in pure numpy (fast for the bootstrap)."""
    yt = np.asarray(y_true_bool, dtype=bool)
    yp = np.asarray(pred_bool, dtype=bool)
    tp = float(np.sum(yt & yp))
    fn = float(np.sum(yt & ~yp))
    tn = float(np.sum(~yt & ~yp))
    fp = float(np.sum(~yt & yp))
    rec_pos = tp / max(tp + fn, 1.0)
    rec_neg = tn / max(tn + fp, 1.0)
    return (rec_pos + rec_neg) / 2.0


def auroc_metric(y_true_bool: np.ndarray, scores: np.ndarray) -> float:
    if len(np.unique(y_true_bool)) < 2:
        return float("nan")
    return float(roc_auc_score(y_true_bool, scores))


def spearman_metric(y_true: np.ndarray, values: np.ndarray) -> float:
    return float(spearmanr(y_true, values).statistic)
