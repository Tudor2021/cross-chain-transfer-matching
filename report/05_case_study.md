# 5. Case study on initial data

**Data:** 24 November 2026, Across Ethereum → Arbitrum: **531 deposits** (USDC 293, WETH 186,
USDT 35, WBTC 17) and **2,778 payouts** on Arbitrum. Only ~20% of the payouts belong to the studied
deposits; the rest are false candidates.

**What the data shows (E0).** The median latency is **2 s** (p99: 100 s), and the median fee is
**0.014%** (p99: 2.6%, for small amounts). **In 75% of transfers**, the funds arrive at the same
address they were deposited from.

**Example.** 0.00051545 WETH deposited on Ethereum, 0.00051096 WETH received on Arbitrum **after
1 s**, at the same address: $\varphi \approx 0.87\% \le 1\%$ and there is a single candidate, so H1
links them correctly without `depositId`.

## 5.1 E1 – linking transfers (RQ1)

| Strategy | Precision | Recall | F1 |
|---|---|---|---|
| B0 random | 0.982 | 0.915 | 0.947 |
| B1 amount only | 0.850 | 0.812 | 0.830 |
| B2 time only | 0.945 | 0.936 | 0.940 |
| **H1 amount + time** | **1.000** | **0.938** | **0.968** |

H1 links 498 of the 531 transfers **without a single wrong link**. Each signal taken separately makes
mistakes. The 33 missed pairs have a fee > 1% (17), a token swap on the way (8), a latency > 10 min
(5) or a negative fee (3).

**High ambiguity (E1b).** On Across, 90% of deposits have a single candidate, so B0 also scores well.
When we widen Δ to 6 h and ε to 20% (8.4 candidates per deposit), **B0 drops to F1 0.31, while H1
stays at 0.98**. The advantage therefore comes from the cost function and the global assignment.

## 5.2 E2 – splitting the amount (RQ2)

| k (pieces) | 1 | 3 | 5 | 10 |
|---|---|---|---|---|
| Value traced, ε = 1% | 0.94 | 0.91 | 0.89 | 0.85 |
| Value traced, ε = 5% | 0.97 | 0.96 | 0.95 | 0.93 |

![Effect of splitting the amount into k pieces (50 flows, 10 runs)](results/e2_split.svg){width=78%}

Precision stays ≥ 99.8% in all cases. The loss comes from the small pieces, whose relative fee
exceeds ε. The relayer's latency, which the adversary does not control, stays the same, so **on a
fast bridge, splitting alone does not provide anonymity**.

## 5.3 E3 – sensitivity (RQ3)

With Δ fixed, F1 varies by **0.093** between ε = 0.1% and 5%. With ε fixed, F1 varies by only
**0.013** between Δ = 30 s and 1 h. **The fee tolerance matters ~7 times more** than the time window.

![F1 of H1 by Δ and ε](results/e3_sensitivity.svg){width=78%}

A posteriori calibration (Δ = 30 min, ε = 5%) would raise F1 to 0.988, but it has to be validated on
new data.

## 5.4 Conclusions

Using only generic public data, transfers are linked with **100% precision and F1 0.968**, comparable
to the 92–96% rates of [5]–[7], which use the bridge's internal fields. The results cover one day, one
route and a fast bridge, so generalization still has to be checked, following the plan in chapter 3.
Concrete directions: an amount-dependent tolerance, $\varepsilon(a) = c_0 + g/a$, and linking swaps
between tokens.

The code (`code/`), data (`data/`), results (`results/`) and history are in the git repository. The
experiments can be rerun with `python3 code/experiments.py`.
