"""Network analysis and robustness simulation on a weighted adjacency matrix W (W[i, j] = i exports to j).

Model: every surviving importer keeps its consumption fixed (= baseline imports). Supply lost to removed
nodes/edges is re-sourced from surviving exporters, who can ship at most (1 + surge) x baseline exports.
Rerouting uses existing partners only, or any exporter when newlinks=True (iterative proportional
allocation with exporter capacity limits).
"""
import warnings
import numpy as np
import igraph as ig
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from align import align

NODE_STRATS = ("random", "out_strength", "in_strength", "betweenness", "pagerank_out", "eigenvector")
EDGE_STRATS = ("random", "heaviest", "lightest")


def nz(x):
    x = float(x)
    return x if np.isfinite(x) else 0.0


def to_graph(W, thr=0.0):
    i, j = np.nonzero(W > thr)
    g = ig.Graph(n=W.shape[0], edges=list(zip(i.tolist(), j.tolist())), directed=True)
    return g, W[i, j]


def betweenness(W):
    """Directed betweenness with distance = median_flow / flow (heavier link = shorter)."""
    n = W.shape[0]
    g, w = to_graph(W)
    if g.ecount() == 0:
        return np.zeros(n)
    b = np.array(g.betweenness(directed=True, weights=(np.median(w) / w).tolist()))
    return b / max((n - 1) * (n - 2), 1)


def pagerank(W, reverse=False):
    g, w = to_graph(W.T if reverse else W)
    if g.ecount() == 0:
        return np.full(W.shape[0], 1 / W.shape[0])
    return np.array(g.pagerank(directed=True, weights=w.tolist()))


def centralities(W):
    g, _ = to_graph(W)
    return {
        "in_strength": W.sum(0), "out_strength": W.sum(1),
        "in_degree": np.array(g.indegree(), float), "out_degree": np.array(g.outdegree(), float),
        "pr_in": pagerank(W),                      # importance as a destination
        "pr_out": pagerank(W, reverse=True),       # importance as a supplier
        "betweenness": betweenness(W),
        "closeness": np.array(g.closeness(mode="all", normalized=True), float),
    }


def topology(W):
    n = W.shape[0]
    g, _ = to_graph(W)
    gu = g.as_undirected(mode="collapse")
    ex, im, tot = W.sum(1), W.sum(0), W.sum()
    m = g.ecount()
    return {
        "nodes": n, "edges": m, "density": nz(m / (n * (n - 1))),
        "reciprocity": nz(g.reciprocity()),
        "clustering": nz(gu.transitivity_undirected(mode="zero")),
        "avg_path": nz(gu.average_path_length(directed=False, unconn=True)),
        "diameter": int(gu.diameter(directed=False, unconn=True)),
        "lwcc": max(g.connected_components(mode="weak").sizes()),
        "scc": len(g.connected_components(mode="strong")),
        "volume": float(tot), "hhi_exports": nz(((ex / tot) ** 2).sum()), "hhi_imports": nz(((im / tot) ** 2).sum()),
    }


def network_payload(codes, names, W, year, max_edges=600):
    c = centralities(W)
    def partners(w):
        return [{"name": names[j], "w": float(w[j])} for j in np.argsort(-w)[:5] if w[j] > 0]
    nodes = [{"code": int(codes[i]), "name": names[i], **{k: nz(v[i]) for k, v in c.items()},
              "buyers": partners(W[i, :]), "suppliers": partners(W[:, i])} for i in range(len(codes))]
    flat = np.argsort(W.ravel())[::-1][: min(max_edges, int((W > 0).sum()))]
    ii, jj = np.unravel_index(flat, W.shape)
    edges = [{"s": int(codes[a]), "t": int(codes[b]), "w": float(W[a, b])} for a, b in zip(ii, jj)]
    return {"year": year, "nodes": nodes, "edges": edges, "topology": topology(W)}


def year_summary(codes, names, W, ru=None, ua=None):
    ex, im, tot = W.sum(1), W.sum(0), W.sum()

    def top(v):
        return [{"code": int(codes[i]), "name": names[i], "share": float(100 * v[i] / tot)} for i in np.argsort(v)[::-1][:10]]

    def focus(c):
        i = np.flatnonzero(codes == c) if c is not None else []
        return (float(100 * ex[i[0]] / tot), int((W[i[0]] > 0).sum())) if len(i) else (0.0, 0)

    s = topology(W)
    s["ru_share"], s["ru_partners"] = focus(ru)
    s["ua_share"], s["ua_partners"] = focus(ua)
    s["top_exporters"], s["top_importers"] = top(ex), top(im)
    return s


# ---------------------------------------------------------------- simulation
def reroute(W, Wd, D, cap, alive, surge, newlinks, iters=30, block=None):
    n, totD = len(D), D.sum()
    for _ in range(iters):
        short = np.maximum(D - W.sum(0), 0) * alive
        if short.sum() <= 1e-9 * totD:
            break
        spare = np.maximum(cap * (1 + surge) - W.sum(1), 0)
        if newlinks:
            P = np.repeat(spare[:, None], n, axis=1)
            np.fill_diagonal(P, 0)
        else:
            P = Wd * spare[:, None]
        if block is not None:
            P[block] = 0
        cs = P.sum(0)
        need = np.divide(short, cs, out=np.zeros(n), where=cs > 0)
        R = P * need[None, :]
        out = R.sum(1)
        f = np.where(out > spare, spare / np.maximum(out, 1e-300), 1.0)
        A = R * f[:, None]
        if A.sum() <= 1e-9 * totD:
            break
        W += A
    return W


def evaluate(W, W0, D, alive, mask=None):
    """(unmet %, affected %, retained %, lwcc %, local unmet %); local = demand-weighted unmet among `mask` importers."""
    n = len(D)
    Da = D * alive
    deliv = np.minimum(W.sum(0), Da)
    short = Da - deliv
    pos = Da > 0
    _, lab = connected_components(csr_matrix(W > 1e-9 * W0.sum()), directed=True, connection="weak")
    totD = Da.sum()
    local = 0.0
    if mask is not None and Da[mask].sum() > 0:
        local = nz(100 * short[mask].sum() / Da[mask].sum())
    return (nz(100 * short.sum() / totD) if totD > 0 else 0.0,
            nz(100 * np.count_nonzero((short > 0.1 * Da) & pos) / max(pos.sum(), 1)),
            nz(100 * deliv.sum() / D.sum()),
            100 * np.bincount(lab).max() / n,
            local)


def node_case(W0, D, X, removed, surge, newlinks):
    """Remove nodes (their demand disappears too) and reroute. Returns (W, alive, customers); customers = surviving
    importers that bought directly from a removed node."""
    n = W0.shape[0]
    alive = np.ones(n, bool)
    alive[removed] = False
    Wd = W0.copy()
    Wd[removed, :] = 0
    Wd[:, removed] = 0
    W = reroute(Wd.copy(), Wd, D, X * alive, alive, surge, newlinks)
    return W, alive, alive & (W0[removed].sum(0) > 0)


def edge_case(W0, D, X, E, surge, newlinks):
    """Remove routes E (rows of [exporter, importer]) and reroute. Returns (W, alive, receivers of the removed routes)."""
    n = W0.shape[0]
    alive = np.ones(n, bool)
    Wd = W0.copy()
    Wd[E[:, 0], E[:, 1]] = 0
    W = reroute(Wd.copy(), Wd, D, X, alive, surge, newlinks)
    recv = np.zeros(n, bool)
    recv[E[:, 1]] = True
    return W, alive, recv


def sim_nodes(W0, removed, surge, newlinks):
    D, X = W0.sum(0), W0.sum(1)
    W, alive, cust = node_case(W0, D, X, removed, surge, newlinks)
    return evaluate(W, W0, D, alive, cust)


def sim_edges(W0, E, surge, newlinks):
    D, X = W0.sum(0), W0.sum(1)
    W, alive, recv = edge_case(W0, D, X, E, surge, newlinks)
    return evaluate(W, W0, D, alive, recv)


def eigenvector_out(W):
    """Supplier-side weighted eigenvector centrality (reversed graph: an exporter is central when its customers are).
    Falls back to supplier PageRank when ARPACK does not converge or the scores degenerate."""
    pr = pagerank(W, reverse=True)
    g, w = to_graph(W.T)
    if g.ecount() == 0:
        return pr
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ev = np.nan_to_num(np.array(g.eigenvector_centrality(directed=True, scale=True, weights=w.tolist()), float),
                               nan=0.0, posinf=0.0, neginf=0.0)
    except Exception:
        return pr
    ev = np.maximum(ev, 0)
    if ev.max() <= 1e-12:
        return pr
    return ev + 1e-9 * pr / max(pr.max(), 1e-300)     # PageRank only breaks exact ties (e.g. zero-score nodes)


def node_score(W, s):
    if s == "out_strength": return W.sum(1)
    if s == "in_strength": return W.sum(0)
    if s == "pagerank_out": return pagerank(W, reverse=True)
    if s == "eigenvector": return eigenvector_out(W)
    if s == "betweenness": return betweenness(W)
    raise ValueError(f"unknown node strategy {s}")


def node_order(W0, strat, max_k, adaptive, rng):
    n = W0.shape[0]
    if strat == "random":
        return rng.permutation(n)[:max_k]
    if not adaptive:
        return np.argsort(-node_score(W0, strat), kind="stable")[:max_k]
    alive, Wd, order = np.ones(n, bool), W0.copy(), []
    for _ in range(max_k):               # re-rank on the damaged network after each removal
        s = node_score(Wd, strat)
        s[~alive] = -np.inf
        v = int(np.argmax(s))
        order.append(v)
        alive[v] = False
        Wd[v, :] = 0
        Wd[:, v] = 0
    return np.array(order)


def edge_order(W0, E, strat, rng):
    w = W0[E[:, 0], E[:, 1]]
    if strat == "random": return rng.permutation(len(E))
    if strat == "heaviest": return np.argsort(-w, kind="stable")
    if strat == "lightest": return np.argsort(w, kind="stable")
    raise ValueError(f"unknown edge strategy {strat}")


def curve(W0, mode, strat, steps, max_frac, runs, adaptive, surge, newlinks, seed):
    """Runs in a worker process; takes only the matrix, so it is picklable under any start method."""
    n = W0.shape[0]
    E = np.argwhere(W0 > 0)
    total = n if mode == "node" else len(E)
    max_k = int(np.clip(int(max_frac * total), 1, total))
    ks = np.unique(np.round(np.linspace(0, max_k, steps + 1)).astype(int))
    nrun = runs if strat == "random" else 1
    acc = np.zeros((len(ks), 5))
    for r in range(nrun):
        rng = np.random.default_rng(seed * 1000 + r)
        order = node_order(W0, strat, max_k, adaptive, rng) if mode == "node" else edge_order(W0, E, strat, rng)
        for a, k in enumerate(ks):
            acc[a] += sim_nodes(W0, order[:k], surge, newlinks) if mode == "node" else sim_edges(W0, E[order[:k]], surge, newlinks)
    acc /= nrun
    return {"x": (100 * ks / total).tolist(), "unmet": acc[:, 0].tolist(), "affected": acc[:, 1].tolist(),
            "retained": acc[:, 2].tolist(), "lwcc": acc[:, 3].tolist(), "local": acc[:, 4].tolist()}


def _pct(a, b):
    return nz(100 * a / b) if b > 0 else 0.0


def sensitivity(codes, names, W0, mode, surge, newlinks, top, focus_k):
    """Remove every exporter (node mode) or each of the `top` heaviest routes (edge mode) ALONE and measure the damage
    locally (direct customers / receivers) and globally. Runs in a worker process."""
    n = W0.shape[0]
    D, X, tot = W0.sum(0), W0.sum(1), W0.sum()
    if mode == "edge":
        E = np.argwhere(W0 > 0)
        E = E[np.argsort(-W0[E[:, 0], E[:, 1]], kind="stable")[:top]]
        routes = []
        for i, j in E:
            W, alive, recv = edge_case(W0, D, X, np.array([[i, j]]), surge, newlinks)
            m = evaluate(W, W0, D, alive)
            w = float(W0[i, j])
            routes.append({"exporter_code": int(codes[i]), "exporter": names[i], "importer_code": int(codes[j]),
                           "importer": names[j], "w": w, "unmet": m[0], "retained": m[2],
                           "importer_direct_pct": _pct(w, D[j]),
                           "importer_residual_pct": _pct(max(D[j] - W[:, j].sum(), 0), D[j]),
                           "exporter_loss_pct": _pct(w, X[i])})
        routes.sort(key=lambda r: (-r["unmet"], -r["importer_residual_pct"]))
        return {"mode": "edge", "routes": routes}

    exp = np.flatnonzero(X > 0)
    if len(exp) == 0:
        return {"mode": "node", "exporters": [], "importers": []}
    R = np.zeros((len(exp), n))                       # residual % of each importer after removing exporter exp[r] alone
    rows = []
    for r, e in enumerate(exp):
        W, alive, cust = node_case(W0, D, X, np.array([e]), surge, newlinks)
        m = evaluate(W, W0, D, alive, cust)
        Da = D * alive
        short = np.maximum(Da - W.sum(0), 0)
        R[r] = np.divide(100 * short, D, out=np.zeros(n), where=D > 0)
        oth = alive & ~cust & (D > 0)
        cj = np.flatnonzero(cust)
        hit = cj[np.argsort(-R[r, cj], kind="stable")[:5]]
        rows.append({"code": int(codes[e]), "name": names[e], "share": _pct(X[e], tot), "unmet": m[0], "affected": m[1],
                     "retained": m[2], "lwcc": m[3], "customers": int(len(cj)), "local_unmet": m[4],
                     "local_short": int(np.count_nonzero(short[cj] > 0.1 * D[cj])),
                     "others_unmet": _pct(short[oth].sum(), D[oth].sum()),
                     "top_hit": [{"code": int(codes[j]), "name": names[j], "direct_pct": _pct(W0[e, j], D[j]),
                                  "residual_pct": nz(R[r, j])} for j in hit]})
    rows.sort(key=lambda x: -x["unmet"])

    focus = np.argsort(-X[exp], kind="stable")[:focus_k]       # rows of R for the largest exporters
    self_rm = exp[:, None] == np.arange(n)[None, :]            # [r, j]: importer j is itself the removed country
    cnt = (~self_rm[focus]).sum(0)
    mean = np.divide((R[focus] * ~self_rm[focus]).sum(0), cnt, out=np.zeros(n), where=cnt > 0)
    Rw = np.where(self_rm, 0.0, R)
    worst_r = Rw.argmax(0)
    importers = [{"code": int(codes[j]), "name": names[j], "demand": float(D[j]), "mean_unmet": nz(mean[j]),
                  "worst_unmet": nz(Rw[worst_r[j], j]), "worst_exporter": names[exp[worst_r[j]]],
                  "worst_code": int(codes[exp[worst_r[j]]])}
                 for j in np.argsort(-mean, kind="stable") if D[j] > 0][:top]
    return {"mode": "node", "exporters": rows[:top], "importers": importers}


def _top(v, ok, k):
    """Indices of the k largest positive entries of v among those allowed by the mask ok."""
    o = np.argsort(-np.where(ok, v, 0.0), kind="stable")[:k]
    return [int(i) for i in o if ok[i] and v[i] > 0]


def _backtest(codes, names, W0, Wd, Wb, D, De, X, resid, gain, cust, others, cutters, countries, predicted):
    """Compare a scenario with the real network of a later year (Wb, aligned to `codes`).
    Demand stays at the base year's, so real shortfalls are comparable with the simulated ones.
    cutters: exporters touched by the shock (excluded from the gap-filler lists); predicted: the scenario's own headline numbers."""
    M, Xb = Wb.sum(0), Wb.sum(1)
    short = np.maximum(De - M, 0)

    mask = (W0 - Wd) > 0
    lossm = np.where(mask, W0 - Wd, 0.0)
    base_row, loss_row, act_row = (W0 * mask).sum(1), lossm.sum(1), (Wb * mask).sum(1)
    base, loss, act = base_row.sum(), loss_row.sum(), act_row.sum()
    per = [{"code": int(codes[i]), "name": names[i], "baseline": float(base_row[i]), "modelled_loss": float(loss_row[i]),
            "actual": float(act_row[i]), "modelled_loss_pct": _pct(loss_row[i], base_row[i]),
            "actual_loss_pct": _pct(base_row[i] - act_row[i], base_row[i])}
           for i in np.argsort(-base_row, kind="stable")[:10] if base_row[i] > 0]

    L = max(base - act, 0.0)
    cust_short = short[cust].sum()
    actual = {"direct_unmet": _pct(L, De.sum()), "residual_unmet": _pct(short.sum(), De.sum()),
              "customers_unmet": _pct(cust_short, De[cust].sum()), "others_unmet": _pct(short[others].sum(), De[others].sum()),
              "retained": _pct(np.minimum(M, De).sum(), D.sum()),
              "recovered_pct": float(np.clip(nz(100 * (1 - cust_short / L)), 0, 100)) if L > 0 else 0.0}

    imp = []
    for c in sorted(countries, key=lambda c: -c["direct_loss"])[:20]:
        j = int(np.flatnonzero(codes == c["code"])[0])
        imp.append({"code": c["code"], "name": c["name"], "demand": c["demand"], "direct_pct": c["direct_pct"],
                    "predicted_pct": c["residual_pct"], "actual_pct": _pct(short[j], D[j]),
                    "actual_change_pct": _pct(M[j] - D[j], D[j]), "customer": bool(cust[j])})

    real = Xb - X
    pred_top, real_top = _top(gain, ~cutters, 5), _top(real, ~cutters, 5)
    sup = [{"code": int(codes[i]), "name": names[i], "predicted_extra": float(gain[i]), "predicted_extra_pct": _pct(gain[i], X[i]),
            "actual_extra": float(real[i]), "actual_extra_pct": _pct(real[i], X[i]),
            "predicted_rank": pred_top.index(i) + 1 if i in pred_top else None,
            "actual_rank": real_top.index(i) + 1 if i in real_top else None}
           for i in sorted(set(pred_top) | set(real_top), key=lambda i: -gain[i])]

    k = np.flatnonzero(cust & (D > 0))
    pp, aa = 100 * resid[k] / D[k], 100 * short[k] / D[k]
    corr = nz(np.corrcoef(pp, aa)[0, 1]) if len(k) >= 3 and pp.std() > 0 and aa.std() > 0 else None
    mae = nz(np.average(np.abs(pp - aa), weights=D[k])) if len(k) else None
    return {"volume_change_pct": _pct(Wb.sum() - W0.sum(), W0.sum()),
            "cut": {"baseline": float(base), "modelled_loss": float(loss), "actual": float(act), "modelled_loss_pct": _pct(loss, base),
                    "actual_loss_pct": _pct(base - act, base), "per_exporter": per},
            "predicted": predicted, "actual": actual, "importers": imp, "suppliers": sup,
            "agreement": {"importer_corr": corr, "importer_mae": mae, "supplier_overlap": len(set(pred_top) & set(real_top)),
                          "supplier_top": len(pred_top)}}


def scenario(codes, names, W0, reductions, surge, newlinks, routes=None, offline=None, later=None):
    """Cut the exports of the given countries (reductions: code -> fraction 0..1) and reroute.
    routes: (exporter_code, importer_code | None) -> (reduction, redirect); banned routes cannot regrow while rerouting,
    None = the exporter's whole row (same as a country cut). offline: importer codes whose demand disappears.
    later: year -> (codes, W) of every loaded year after the base year; adds "backtest" (per year, string keys) comparing the
    modelled shock with what the real network of that year shows, holding demand at the base year's."""
    n = W0.shape[0]
    idx = {int(c): k for k, c in enumerate(codes)}
    D, X = W0.sum(0), W0.sum(1)
    scale = np.ones(n)
    for c, r in reductions.items():
        i = np.flatnonzero(codes == c)
        if len(i): scale[i[0]] = 1 - r
    red, redir = np.zeros((n, n)), np.ones(n, bool)
    for (e, m), (r, rd) in (routes or {}).items():
        if (i := idx.get(int(e))) is None: continue
        if m is None:
            scale[i] = min(scale[i], 1 - r)
        elif (j := idx.get(int(m))) is not None and i != j:
            red[i, j] = max(red[i, j], r)
            if not rd: redir[i] = False
    block = red > 0
    cutm = scale < 1
    Ws = W0 * scale[:, None]
    lost = Ws * red
    Wd = Ws - lost
    cap = X * scale - np.where(redir, 0, lost.sum(1))
    alive = np.ones(n, bool)
    for c in offline or ():
        if (j := idx.get(int(c))) is not None: alive[j] = False
    De = D * alive
    Wd[:, ~alive] = 0
    W = reroute(Wd.copy(), Wd, De, cap, alive, surge, newlinks, block=block if block.any() else None)
    pre, post = evaluate(Wd, W0, D, alive), evaluate(W, W0, D, alive)
    direct, resid = De - Wd.sum(0), np.maximum(De - W.sum(0), 0)
    dep = (W0 * (cutm[:, None] | block)).sum(0) / np.maximum(D, 1e-300)
    cust = (dep > 0) & alive
    countries = [{"code": int(codes[j]), "name": names[j], "demand": float(D[j]), "dependence": float(100 * dep[j]),
                  "direct_loss": float(direct[j]), "direct_pct": nz(100 * direct[j] / D[j]),
                  "residual_pct": nz(100 * resid[j] / D[j]), "customer": True}
                 for j in range(n) if direct[j] > 1e-9 * D.sum()]
    gain = W.sum(1) - Wd.sum(1)
    suppliers = [{"code": int(codes[i]), "name": names[i], "extra": float(gain[i]), "extra_pct": nz(100 * gain[i] / X[i])}
                 for i in np.argsort(-gain)[:10] if gain[i] > 0]

    def group(m):
        return {"unmet_pct": _pct(resid[m].sum(), De[m].sum()), "short": int(np.count_nonzero(resid[m] > 0.1 * De[m]))}

    others = ~cust & (De > 0)
    pct = np.divide(100 * resid, De, out=np.zeros(n), where=De > 0)
    spill = [j for j in np.argsort(-pct, kind="stable") if others[j] and pct[j] > 1e-6][:10]
    direct_lost, resid_lost = np.maximum(direct, 0).sum(), resid.sum()
    out = {"direct_unmet": pre[0], "residual_unmet": post[0], "affected_direct": pre[1], "affected_after": post[1],
           "removed_share": nz(100 * (W0.sum() - Ws.sum() + lost.sum()) / W0.sum()), "countries": countries, "suppliers": suppliers,
           "cut": [{"code": int(codes[i]), "name": names[i], "partial": not cutm[i],
                    "export_share": _pct(X[i] if cutm[i] else W0[i, block[i]].sum(), W0.sum())}
                   for i in np.flatnonzero(cutm | block.any(1))],
           "retained": post[2], "lwcc": post[3],
           "recovered_pct": float(np.clip(nz(100 * (1 - resid_lost / direct_lost)), 0, 100)) if direct_lost > 0 else 0.0,
           "local": {"customers": int(cust.sum()), **group(cust)},
           "others": {"countries": int(others.sum()), **group(others)},
           "spillover": [{"code": int(codes[j]), "name": names[j], "demand": float(D[j]), "residual_pct": nz(pct[j])} for j in spill]}
    if later:
        predicted = {"direct_unmet": pre[0], "residual_unmet": post[0], "customers_unmet": out["local"]["unmet_pct"],
                     "others_unmet": out["others"]["unmet_pct"], "retained": post[2], "recovered_pct": out["recovered_pct"]}
        out["backtest"] = {str(y): {"to": int(y), **_backtest(codes, names, W0, Wd, align(codes, c, Wc), D, De, X, resid, gain, cust, others,
                                                              cutm | block.any(1), countries, predicted)}
                           for y, (c, Wc) in later.items()}
    return out
