# 3. Related work

**On a single chain.** Meiklejohn et al. [1] introduce Bitcoin address clustering
(*multi-input*, *change address*), and Victor [2] adapts the idea to Ethereum. Wang et al. [3] link
mixer deposits and withdrawals (Tornado Cash) by address, gas, amount and time. The idea of linking
an input to an output by amount and time comes from here. With bridges, however, the two ends are on
different chains and the fee varies.

**Cross-chain.** Yousaf et al. [4] are the first to track funds across chains (ShapeShift), linking
transactions through data from the service's public API. Lin et al. [5]–[7] automatically link the
transactions of decentralized bridges, with rates of ~92–96%, but they use logs and fields specific
to each bridge. Only ~17% of bridges offer full public tracking, and "soft" heuristics degrade under
high ambiguity [7]. Less than half of the published datasets are still available [8].

| Paper | What it links | Information used | Adversary evaluated |
|---|---|---|---|
| [4] | centralized exchange | service API, amount, time | no |
| [3] | mixer, same chain | addresses, gas, amount, time | partially |
| [5]–[7] | bridges | bridge logs and fields | degradation under ambiguity |
| **this work** | **relayer-based bridge** | **only token, amount, time (+ address)** | **yes: splitting the amount** |

**Where we expect to be as good or better.** *Precision* similar to [5]–[7] on fast bridges, because
there are few candidates. Lower *recall*, because we do not use the internal fields. Better
*applicability* (any bridge, public data only). *Robustness to splitting the amount* is measured
explicitly, and the data and code are public.

**Preparing the validation on real data.** (1) one week of data instead of one day; (2) more routes
(Ethereum → Optimism, Base); (3) a second bridge with public ground truth (for example Stargate);
(4) the dataset of [5], if it is still available, evaluated with the same metrics as the authors;
(5) parameters are calibrated on the case study and evaluated on the new days, without recalibration.
