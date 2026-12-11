# 4. Experimental model

## 4.1 Research questions

- **RQ1:** how accurately can transfers be linked without the bridge's internal data? (E1)
- **RQ2:** how much does performance drop when the amount is split into *k* transfers? (E2)
- **RQ3:** what matters more, the time window Δ or the fee tolerance ε? (E3)

## 4.2 Data

The plan from Lab 3 used the canonical Arbitrum bridge. However, that bridge **does not deduct the
fee from the amount**, so RQ3 would have nothing to measure. We chose **Across**, a relayer-based
bridge: the user deposits on Ethereum, and a relayer pays them the amount minus a fee on Arbitrum,
within seconds. Its events contain `depositId`, so we have **exact ground truth**. The heuristic is
**not** allowed to use this field: it only sees the time, token, amount and address of each transfer.

From public RPCs (`eth_getLogs`) we collect the Ethereum → Arbitrum `FundsDeposited` deposits and
**all** `FilledRelay` payouts on Arbitrum, including those coming from other chains. The latter are
realistic noise, because an observer does not know where a payout comes from.

## 4.3 Formal model

A deposit is $d = (t_d, \tau_d, a_d, u_d)$ (time, token, amount, address), and a payout is
$w = (t_w, \tau_w, a_w, u_w)$. We define the latency $\Delta t = t_w - t_d$ and the relative fee
$\varphi = (a_d - a_w)/a_d$. The **candidate set** of a deposit is:

$$C(d) = \{\, w : \tau_w = \tau_d,\ 0 \le \Delta t \le \Delta,\ 0 \le \varphi \le \varepsilon \,\}$$

Every candidate edge gets a cost, and the pairs are chosen by a **global greedy assignment** (edges
are accepted in increasing order of cost, each $d$ and $w$ at most once):

$$c(d,w) = \alpha\,\frac{\Delta t}{\Delta} + (1-\alpha)\,\frac{\varphi}{\varepsilon} - \beta\,\mathbb{1}[u_d = u_w]$$

Strategies compared: **B0** random candidate, **B1** amount only, **B2** time only,
**H1** amount + time ($\alpha = 0.5$, the proposed approach), **H2** = H1 + address reuse
($\beta = 1$). Default parameters, fixed a priori: $\Delta = 600$ s, $\varepsilon = 1\%$.

With the ground truth $G$ (the pairs with the same `depositId`) and the matching $M$ we compute:

$$P = \frac{|M \cap G|}{|M|}, \quad R = \frac{|M \cap G|}{|G|}, \quad F_1 = \frac{2PR}{P+R}$$

## 4.4 Adversary model

For 50 real pairs, the amount $A$ is split into $k$ pieces $a_i = A\,\pi_i$,
$\pi \sim \text{Dirichlet}(1,\dots,1)$, sent within 30 minutes from new addresses. Each piece keeps
the real latency. The fee has a fixed component (gas), modelled per token as
$\varphi(a) = c_0 + g/a$ and estimated by regression on $G$. Small pieces therefore pay a higher
percentage and can exceed ε. We measure the **share of value traced** $V$ (averaged over flows and
over 10 runs).

## 4.5 Experiments and validation

| Exp. | What varies | What it measures |
|---|---|---|
| E1 / E1b | the strategy; wider Δ and ε (ambiguity) | P, R, F1 |
| E2 | $k \in \{1..10\}$, $\varepsilon \in \{1\%, 5\%\}$ | $V$, precision |
| E3 | $\Delta \in [30\text{ s}, 1\text{ h}]$, $\varepsilon \in [0.1\%, 5\%]$ | F1 of H1 |

The validation relies on: exact ground truth; baselines on the same data; parameters fixed a priori;
10 seeds for the random components; unit tests. **Limitations:** a single day, a single route, a fast
bridge.

**Technologies.** Python, standard library only (including Keccak-256, implemented and tested
locally), so it runs without installing anything. Alternatives: web3.py, pandas. The data comes
directly from public RPCs, without an account; the alternatives (Etherscan, Dune, BigQuery) need an
API key. Versioning is done in git.
