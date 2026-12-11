import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from across import DEPOSIT_TOPIC, FILL_TOPIC, decode_deposit  # noqa: E402
from keccak import event_topic, keccak256  # noqa: E402
from model import (Params, Transfer, flow_metrics, greedy_assignment, ground_truth,  # noqa: E402
                   match, metrics, split_adversary)


def T(uid, t, amount, key, token="USDC", addr="0xa"):
    return Transfer(uid, t, token, amount, addr, key)


class KeccakTest(unittest.TestCase):
    def test_known_vectors(self):
        self.assertEqual(keccak256(b"").hex(),
                         "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
        self.assertEqual(event_topic("Transfer(address,address,uint256)"),
                         "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef")

    def test_across_topics(self):
        # values observed in the real SpokePool logs
        self.assertEqual(DEPOSIT_TOPIC,
                         "0x32ed1a409ef04c7b0227189c3a103dc5ac10e775a15b785dcc510201f7c25ad3")
        self.assertEqual(FILL_TOPIC,
                         "0x44b559f101f8fbcc8a0ea43fa91a05a729a5ea6e14a7c75aa750374690137208")


class DecodeTest(unittest.TestCase):
    def test_decode_deposit(self):
        words = ["c02aaa39b223fe8d0a0e5c4f27ead9083c756cc2", "82af49447d8a07e3bd95bd0d56f35241523fbab1",
                 format(10 ** 18, "x"), format(999 * 10 ** 15, "x"), "6b081363", "6b082f83", "0",
                 "543862494d083babc171ae399170dc14f78e031f", "0", "140", "0"]
        log = {"topics": [DEPOSIT_TOPIC, "0x" + format(42161, "064x"), "0x" + format(7, "064x"),
                          "0x" + "0" * 24 + "543862494d083babc171ae399170dc14f78e031f"],
               "data": "0x" + "".join(w.rjust(64, "0") for w in words),
               "transactionHash": "0xabc", "logIndex": "0x1", "blockNumber": "0x10",
               "blockTimestamp": "0x64"}
        r = decode_deposit(log)
        self.assertEqual(r["destination_chain"], 42161)
        self.assertEqual(r["deposit_id"], 7)
        self.assertEqual(r["input_amount"], 10 ** 18)
        self.assertEqual(r["output_amount"], 999 * 10 ** 15)
        self.assertEqual(r["depositor"], "0x543862494d083babc171ae399170dc14f78e031f")
        self.assertEqual(r["ts"], 100)


class MatchTest(unittest.TestCase):
    def setUp(self):
        self.D = [T("d1", 0, 100.0, 1), T("d2", 5, 250.0, 2), T("d3", 10, 100.0, 3)]
        self.W = [T("w1", 8, 99.9, 1), T("w2", 12, 249.5, 2), T("w3", 20, 99.95, 3),
                  T("w4", 30, 50.0, 99)]
        self.G = ground_truth(self.D, self.W)

    def test_ground_truth(self):
        self.assertEqual(self.G, {("d1", "w1"), ("d2", "w2"), ("d3", "w3")})

    def test_h1_perfect_on_clean_data(self):
        M = match(self.D, self.W, Params(delta=60, eps=0.01), "H1")
        self.assertEqual(metrics(M, self.G)["f1"], 1.0)

    def test_window_excludes_late_fill(self):
        M = match(self.D, self.W, Params(delta=5, eps=0.01), "H1")
        self.assertNotIn(("d3", "w3"), M)

    def test_negative_fee_is_not_candidate(self):
        D, W = [T("d", 0, 100.0, 1)], [T("w", 3, 101.0, 1)]
        self.assertEqual(match(D, W, Params(), "H1"), set())

    def test_token_must_match(self):
        D, W = [T("d", 0, 100.0, 1, token="USDC")], [T("w", 3, 99.9, 1, token="USDT")]
        self.assertEqual(match(D, W, Params(), "H1"), set())

    def test_greedy_is_one_to_one(self):
        M = greedy_assignment([(0.1, "d1", "w1"), (0.2, "d2", "w1"), (0.3, "d1", "w2")])
        self.assertEqual(M, {("d1", "w1")})

    def test_address_reuse_breaks_tie(self):
        D = [T("d1", 0, 100.0, 1, addr="0xA"), T("d2", 0, 100.0, 2, addr="0xB")]
        W = [T("w1", 5, 99.9, 1, addr="0xA"), T("w2", 5, 99.9, 2, addr="0xB")]
        G = ground_truth(D, W)
        self.assertEqual(metrics(match(D, W, Params(), "H2"), G)["f1"], 1.0)

    def test_metrics(self):
        m = metrics({("a", "x"), ("b", "y")}, {("a", "x"), ("c", "z")})
        self.assertEqual((m["precision"], m["recall"]), (0.5, 0.5))


class AdversaryTest(unittest.TestCase):
    def test_split_preserves_value_and_counts(self):
        D = [T(f"d{i}", i * 100, 1000.0 + i, i) for i in range(10)]
        W = [T(f"w{i}", i * 100 + 4, (1000.0 + i) * 0.999, i) for i in range(10)]
        G = ground_truth(D, W)
        D2, W2, G2, flows = split_adversary(D, W, G, k=3, n_flows=4, spread=60, seed=1)
        self.assertEqual(len(D2), 10 - 4 + 12)
        self.assertEqual(len(G2), 6 + 12)
        for f in flows.values():
            self.assertAlmostEqual(sum(a for _, _, a in f["pairs"]), f["amount"])
        M = match(D2, W2, Params(delta=60, eps=0.01), "H1")
        fm = flow_metrics(M, flows)
        self.assertTrue(0.0 <= fm["value_traced"] <= 1.0 + 1e-9)


if __name__ == "__main__":
    unittest.main()
