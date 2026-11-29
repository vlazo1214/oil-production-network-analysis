"""Backtest at annual resolution: compare the simulation started from year a with the real network of a later year."""
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

import sim
from align import align

TOP_ORDER, TOP_MOVERS = 15, 10


def _pct(a, b):
    return sim.nz(100 * a / b) if b > 0 else 0.0


def _observed(W0, Wb, D, M):
    """Whole-network real outcome in year c against base-year demand (same definitions as sim.evaluate)."""
    n, totD = len(D), D.sum()
    short = np.maximum(D - M, 0)
    ratio = min(Wb.sum() / W0.sum(), 1.0) if W0.sum() > 0 else 0.0     # only a shrinking market lowers the demand baseline
    short_adj = np.maximum(D * ratio - M, 0)
    pos = D > 0
    _, lab = connected_components(csr_matrix(Wb > 1e-9 * W0.sum()), directed=True, connection="weak")
    return {"unmet": _pct(short.sum(), totD), "unmet_adj": _pct(short_adj.sum(), ratio * totD),
            "affected": sim.nz(100 * np.count_nonzero((short > 0.1 * D) & pos) / max(pos.sum(), 1)),
            "retained": _pct(np.minimum(M, D).sum(), totD),
            "lwcc": sim.nz(100 * np.bincount(lab).max() / n) if n else 0.0}


def _node_item(i, codes, names, X0, Xc):
    return {"code": int(codes[i]), "name": names[i], "base": sim.nz(X0[i]), "actual": sim.nz(Xc[i]),
            "lost_pct": _pct(X0[i] - Xc[i], X0[i])}


def _edge_item(e, codes, names, W0, Wb):
    i, j = e
    return {"exporter_code": int(codes[i]), "exporter": names[i], "importer_code": int(codes[j]), "importer": names[j],
            "base": sim.nz(W0[i, j]), "actual": sim.nz(Wb[i, j]), "lost_pct": _pct(W0[i, j] - Wb[i, j], W0[i, j])}


def pair(codes_a, names_a, Wa, codes_b, Wb_raw, mode, steps, max_frac, surge, newlinks):
    codes = np.asarray(codes_a)
    W0 = np.asarray(Wa, float)
    Wb = align(codes, codes_b, np.asarray(Wb_raw, float))
    n, tot = len(codes), W0.sum()
    D, M = W0.sum(0), Wb.sum(0)

    if mode == "node":
        cand = np.arange(n)
        base, actual = W0.sum(1), Wb.sum(1)
        total = n
    else:
        cand = np.argwhere(W0 > 0)
        base, actual = W0[cand[:, 0], cand[:, 1]], Wb[cand[:, 0], cand[:, 1]]
        total = len(cand)
    diff = base - actual                                  # positive = volume really lost
    ranked = np.argsort(-diff, kind="stable")
    max_k = int(np.clip(int(max_frac * total), 1, total))
    order = ranked[diff[ranked] > 0][:max_k]
    ks = np.unique(np.round(np.linspace(0, max_k, steps + 1)).astype(int))
    ks = ks[ks <= len(order)]

    def item(idx):
        if mode == "node":
            return _node_item(idx, codes, names_a, base, actual)
        return _edge_item(cand[idx], codes, names_a, W0, Wb)

    def with_change(idx):
        return {**item(idx), "change": sim.nz(actual[idx] - base[idx])}

    # simulation: the real top-k losers removed entirely
    acc = np.zeros((len(ks), 5))
    for a, k in enumerate(ks):
        sel = order[:k] if mode == "node" else cand[order[:k]]
        acc[a] = sim.sim_nodes(W0, sel, surge, newlinks) if mode == "node" else sim.sim_edges(W0, sel, surge, newlinks)

    # real shortfall among the customers of the first k items; `first` = position at which each importer is first reached
    inf = len(order) + 1
    first, rank = np.full(n, inf), np.full(n, inf)
    if len(order):
        if mode == "node":
            reach = W0[order] > 0                          # (K, n)
            hit = reach.any(0)
            first[hit] = reach.argmax(0)[hit]
            rank[order] = np.arange(len(order))
        else:
            np.minimum.at(first, cand[order, 1], np.arange(len(order)))
    short = np.maximum(D - M, 0)
    local = []
    for k in ks:
        m = first < k
        if mode == "node":
            m &= rank >= k                                 # the removed exporters themselves are not customers
        local.append(_pct(short[m].sum(), D[m].sum()))

    pad = lambda v: np.concatenate(([0.0], np.cumsum(v)))[ks]
    lost_cum, carried_cum = pad(diff[order]), pad(base[order])
    # movers
    change = actual - base
    by = np.argsort(change, kind="stable")
    losers = [i for i in by[:TOP_MOVERS] if change[i] < 0]
    gainers = [i for i in by[::-1][:TOP_MOVERS] if change[i] > 0]

    return {
        "mode": mode,
        "volume_change_pct": _pct(Wb.sum() - tot, tot),
        "observed": _observed(W0, Wb, D, M),
        "hindsight": {
            "label": "Exporters ranked by the volume they really lost" if mode == "node"
                     else "Routes ranked by the volume they really lost",
            "order": [item(i) for i in order[:TOP_ORDER]],
            "sim": {"x": (100 * ks / total).tolist(), "unmet": acc[:, 0].tolist(), "affected": acc[:, 1].tolist(),
                    "retained": acc[:, 2].tolist(), "lwcc": acc[:, 3].tolist(), "local": acc[:, 4].tolist()},
            "observed": {"x": (100 * ks / total).tolist(), "local": local,
                         "lost_share": [_pct(v, tot) for v in lost_cum],
                         "removed_share": [_pct(v, tot) for v in carried_cum]},
        },
        "movers": {"losers": [with_change(i) for i in losers], "gainers": [with_change(i) for i in gainers]},
    }
