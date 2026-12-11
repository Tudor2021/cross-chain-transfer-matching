# Cross-chain transfer matching

Can a transfer that goes through a crypto bridge be followed from one blockchain to the other using only public information?

A bridge takes a deposit on one chain and pays it out on another, and the two transactions are not linked on either chain. This research project matches them by amount, time and fee, without using the bridge's internal identifiers. Those identifiers are used only afterwards, to score the result.

## Results

One day of real data (24 November 2026) from the Across bridge, Ethereum → Arbitrum: 531 deposits and 2,778 payouts, of which only about 20% belong to the studied deposits.

| Strategy | Precision | Recall | F1 |
|---|---|---|---|
| Random candidate | 0.982 | 0.915 | 0.947 |
| Amount only | 0.850 | 0.812 | 0.830 |
| Time only | 0.945 | 0.936 | 0.940 |
| **Amount + time** | **1.000** | **0.938** | **0.968** |

- **No false matches:** amount + time links 498 of the 531 transfers correctly. The 33 it misses have a fee above 1%, a token swap on the way, a delay over 10 minutes, or a negative fee.
- **It holds up when matching gets harder.** With the default limits, 90% of deposits have a single candidate, so even a random pick scores well. With a 6-hour window and a 20% fee tolerance (8.4 candidates per deposit), the random pick drops to F1 0.31, time only stays at 0.94, and amount + time reaches 0.98.
- **Splitting the money barely hides it.** In simulated transfers split into 10 pieces, 85% of the value is still traced.
- **Fee tolerance matters about 7 times more than the time window.**

These numbers cover one day, one route and one fast bridge. How well they generalize is still to be tested.

## How it works

1. **Collect:** a small JSON-RPC client downloads the bridge's events from public nodes and decodes them.
2. **Find candidates:** payouts are grouped by token and sorted by time, so binary search finds those inside the time window. Candidates outside the fee tolerance are dropped.
3. **Match:** each pair gets a cost from its delay and relative fee. Pairs are accepted greedily from the lowest cost, one payout per deposit.
4. **Evaluate:** matches are compared with the real links, and the experiments measure ambiguity, split transfers and sensitivity to the parameters.

The code is plain Python, using only the standard library, including the Keccak-256 hash and the SVG charts.

## Run it

The collected data is in the repository, so the experiments run offline:

```bash
python3 code/experiments.py --tag 2026-11-24_24h   # runs the experiments, writes to results/
python3 -m unittest discover -s code/tests         # unit tests
python3 code/collect.py --start 2026-11-24T00:00:00 --hours 24   # optional: downloads data from public nodes
```

## Repository

| Folder | Contents |
|---|---|
| `code/` | Code: data collection, matching model, experiments, tests |
| `data/` | Raw bridge events |
| `results/` | Experiment results (JSON) and charts (SVG) |
| `report/` | Research report ([PDF](report/report.pdf)) |
| `deliverables/`, `requirements/` | Earlier course deliverables and the assignment, as submitted (in Romanian) |

### Course requirements (Labs 5–8)

| Requirement | Where |
|---|---|
| 1. Experimental model | `report/04_experimental_model.md` (ch. 4) |
| 2. Case study on initial data | code: `code/`, data: `data/raw/`, results: `results/`, chapter: `report/05_case_study.md` |
| 3. Related work and validation plan | `report/03_related_work.md` (ch. 3) |
| 4. Git history | `git log` |
| Report (5 pages) | `report/report.pdf` |
