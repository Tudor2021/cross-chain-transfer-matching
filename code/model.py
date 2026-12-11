"""Formal model of the experiments: the observer's view, the matching heuristics, the metrics.

Notation (see the chapter "Experimental model"):
  D = deposits observed on the source chain, d = (t_d, tok_d, a_d, addr_d)
  W = payouts observed on the destination chain, w = (t_w, tok_w, a_w, addr_w)
  Δt(d,w) = t_w - t_d                (latency)
  φ(d,w)  = (a_d - a_w) / a_d        (relative fee)
  C(d) = { w ∈ W : tok_w = tok_d, 0 <= Δt <= Δ, 0 <= φ <= ε }   (candidate set)
  The heuristic produces a one-to-one matching M ⊆ D × W, compared with the ground truth G.
"""

import bisect
import random
from dataclasses import dataclass, replace

from across import ARBITRUM, ETHEREUM, token_info

INF = float("inf")


@dataclass(frozen=True)
class Transfer:
    uid: str            # internal identifier (tx hash + log index)
    t: int              # timestamp (s)
    token: str          # normalized symbol
    amount: float       # amount in token units
    addr: str           # depositor (source) / recipient (destination)
    key: tuple          # (source chain, depositId) – ONLY for evaluation, hidden from the heuristic


def build_view(deposits, fills):
    """Builds the observer's view (D, W) and the ground truth G from the decoded events."""
    D, W = [], []
    for r in deposits:
        tin, tout = token_info(ETHEREUM, r["input_token"]), token_info(ARBITRUM, r["output_token"])
        if not tin or not tout:
            continue
        D.append(Transfer(f"{r['tx']}:{r['log_index']}", r["ts"], tin[0],
                          r["input_amount"] / 10 ** tin[1], r["depositor"], (ETHEREUM, r["deposit_id"])))
    for r in fills:
        tout = token_info(ARBITRUM, r["output_token"])
        if not tout:
            continue
        W.append(Transfer(f"{r['tx']}:{r['log_index']}", r["ts"], tout[0],
                          r["updated_output_amount"] / 10 ** tout[1], r["updated_recipient"],
                          (r["origin_chain"], r["deposit_id"])))
    G = ground_truth(D, W)
    return D, W, G


def ground_truth(D, W):
    by_key = {w.key: w.uid for w in W}
    return {(d.uid, by_key[d.key]) for d in D if d.key in by_key}


@dataclass(frozen=True)
class Params:
    delta: float = 600.0     # Δ, time window (s)
    eps: float = 0.01        # ε, maximum relative fee
    alpha: float = 0.5       # weight of time in the cost
    beta: float = 0.0        # bonus for address reuse (0 = disabled)


class Index:
    """Payouts grouped by token and sorted by time, for fast candidate lookup."""

    def __init__(self, W):
        self.by_token = {}
        for w in sorted(W, key=lambda x: x.t):
            self.by_token.setdefault(w.token, []).append(w)
        self.times = {k: [w.t for w in v] for k, v in self.by_token.items()}

    def candidates(self, d, p: Params):
        lst = self.by_token.get(d.token, [])
        ts = self.times.get(d.token, [])
        lo = bisect.bisect_left(ts, d.t)
        hi = len(ts) if p.delta == INF else bisect.bisect_right(ts, d.t + p.delta)
        out = []
        for w in lst[lo:hi]:
            phi = (d.amount - w.amount) / d.amount if d.amount > 0 else INF
            if 0 <= phi <= p.eps:
                out.append((w, w.t - d.t, phi))
        return out


def cost(d, w, dt, phi, p: Params):
    nt = 0.0 if p.delta == INF else dt / p.delta
    nf = 0.0 if p.eps == INF else phi / p.eps
    c = p.alpha * nt + (1 - p.alpha) * nf
    if p.beta and d.addr == w.addr:
        c -= p.beta
    return c


def greedy_assignment(edges):
    """One-to-one assignment: edges are accepted in increasing order of cost."""
    used_d, used_w, M = set(), set(), set()
    for c, du, wu in sorted(edges):
        if du not in used_d and wu not in used_w:
            used_d.add(du)
            used_w.add(wu)
            M.add((du, wu))
    return M


def match(D, W, p: Params, strategy: str = "H1", seed: int = 0):
    """Strategies:
    B0 random  – random candidate (no cost criterion)
    B1 amount  – amount only: lowest fee, 24-hour time window
    B2 time    – time only: closest payout, amount ignored (a_w <= a_d)
    H1         – amount + time, combined cost, global assignment
    H2         – H1 + address reuse across chains
    """
    rng = random.Random(seed)
    if strategy == "B1":
        p = replace(p, delta=24 * 3600, alpha=0.0, beta=0.0)
    elif strategy == "B2":
        p = replace(p, eps=1.0, alpha=1.0, beta=0.0)
    elif strategy == "H1":
        p = replace(p, beta=0.0)
    elif strategy == "H2":
        p = replace(p, beta=p.beta or 1.0)
    idx = Index(W)
    edges = []
    for d in D:
        for w, dt, phi in idx.candidates(d, p):
            c = rng.random() if strategy == "B0" else cost(d, w, dt, phi, p)
            edges.append((c, d.uid, w.uid))
    return greedy_assignment(edges)


def metrics(M, G):
    tp = len(M & G)
    prec = tp / len(M) if M else 0.0
    rec = tp / len(G) if G else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"tp": tp, "predicted": len(M), "ground_truth": len(G),
            "precision": prec, "recall": rec, "f1": f1}


def ambiguity(D, W, p: Params):
    """Statistics on the candidate sets C(d) (how crowded the search space is)."""
    idx = Index(W)
    sizes = [len(idx.candidates(d, p)) for d in D]
    n = len(sizes) or 1
    return {"mean_candidates": sum(sizes) / n,
            "share_unique": sum(1 for s in sizes if s == 1) / n,
            "share_empty": sum(1 for s in sizes if s == 0) / n}


def fit_fee_model(D, W, G, max_fee: float = 0.05):
    """Fee model: φ(a) = c0 + g / a, estimated per token by least squares on G.

    c0 = proportional component (LP + relayer margin), g = fixed component (gas), in token
    units. Small pieces therefore pay a higher relative fee.
    """
    dm, wm = {d.uid: d for d in D}, {w.uid: w for w in W}
    pts = {}
    for du, wu in G:
        d, w = dm[du], wm[wu]
        phi = (d.amount - w.amount) / d.amount
        if 0 <= phi <= max_fee:
            pts.setdefault(d.token, []).append((1.0 / d.amount, phi))
    model = {}
    for tok, xy in pts.items():
        n = len(xy)
        mx, my = sum(x for x, _ in xy) / n, sum(y for _, y in xy) / n
        sxx = sum((x - mx) ** 2 for x, _ in xy)
        g = sum((x - mx) * (y - my) for x, y in xy) / sxx if sxx > 0 else 0.0
        g = max(g, 0.0)
        model[tok] = {"c0": max(my - g * mx, 0.0), "g": g, "n": n}
    return model


def split_adversary(D, W, G, k: int, n_flows: int, spread: float, seed: int = 0, fee_model=None):
    """Adversary model (E2): n_flows real pairs become "illicit" flows split into k pieces.

    For each real pair (d, w) with latency L and fee φ:
      - the amount a_d is split using Dirichlet(1,...,1) weights: a_i = a_d * π_i
      - piece i is deposited at t_d + U(0, spread) (sorted), from new addresses (no reuse)
      - payout of piece i: t_i + L, amount a_i * (1 - φ_i), to a new address, where
        φ_i = φ + g/a_i - g/a_d (the fixed fee component g is paid for every piece)
    Returns (D', W', G', flows), where flows maps each flow to its pairs and amounts.
    """
    rng = random.Random(seed)
    dmap, wmap = {d.uid: d for d in D}, {w.uid: w for w in W}
    chosen = rng.sample(sorted(G), min(n_flows, len(G)))
    drop_d = {du for du, _ in chosen}
    drop_w = {wu for _, wu in chosen}
    D2 = [d for d in D if d.uid not in drop_d]
    W2 = [w for w in W if w.uid not in drop_w]
    G2 = {g for g in G if g[0] not in drop_d}
    flows = {}
    for fi, (du, wu) in enumerate(chosen):
        d, w = dmap[du], wmap[wu]
        lat, phi = w.t - d.t, (d.amount - w.amount) / d.amount
        g = (fee_model or {}).get(d.token, {}).get("g", 0.0)
        weights = [rng.gammavariate(1.0, 1.0) for _ in range(k)]
        s = sum(weights)
        offsets = sorted(rng.uniform(0, spread) for _ in range(k)) if k > 1 else [0.0]
        pairs = []
        for i in range(k):
            ai = d.amount * weights[i] / s
            phi_i = phi + g / ai - g / d.amount
            key = ("adv", fi, i)
            di = Transfer(f"adv-d-{fi}-{i}", int(d.t + offsets[i]), d.token, ai,
                          f"adv-src-{fi}-{i}", key)
            wi = Transfer(f"adv-w-{fi}-{i}", int(d.t + offsets[i] + lat), w.token,
                          max(ai * (1 - phi_i), 0.0), f"adv-dst-{fi}-{i}", key)
            D2.append(di)
            W2.append(wi)
            G2.add((di.uid, wi.uid))
            pairs.append((di.uid, wi.uid, ai))
        flows[fi] = {"amount": d.amount, "pairs": pairs}
    return D2, W2, G2, flows


def flow_metrics(M, flows):
    """Metrics on illicit flows.

    value_traced  – average over flows of the share of value linked correctly (every flow weighs
                    the same, so units of different tokens are not mixed)
    flow_detected – share of flows with at least one piece linked correctly
    pair_recall   – share of pieces linked correctly
    """
    fracs, detected, pair_tp, pair_n = [], 0, 0, 0
    for f in flows.values():
        traced = 0.0
        hit = False
        for du, wu, ai in f["pairs"]:
            pair_n += 1
            if (du, wu) in M:
                pair_tp += 1
                traced += ai
                hit = True
        fracs.append(min(traced / f["amount"], 1.0) if f["amount"] else 0.0)
        detected += hit
    n = len(flows) or 1
    return {"value_traced": sum(fracs) / n, "flow_detected": detected / n,
            "pair_recall": pair_tp / pair_n if pair_n else 0.0}
