"""Constants and decoding for the events of the Across bridge (SpokePool, bytes32 version).

Across serves as the test bed: its events contain depositId, which gives us the ground truth
(the real deposit–payout pairs). The evaluated heuristic does NOT use these fields.
"""

from keccak import event_topic

ETHEREUM, ARBITRUM = 1, 42161

SPOKE_POOL = {
    ETHEREUM: "0x5c7BCd6E7De5423a257D81B442095A1a6ced35C5",
    ARBITRUM: "0xe35e9842fceaCA96570B734083f4a58e8F7C5f2A",
}

DEPOSIT_SIG = ("FundsDeposited(bytes32,bytes32,uint256,uint256,uint256,uint256,uint32,uint32,"
               "uint32,bytes32,bytes32,bytes32,bytes)")
FILL_SIG = ("FilledRelay(bytes32,bytes32,uint256,uint256,uint256,uint256,uint256,uint32,uint32,"
            "bytes32,bytes32,bytes32,bytes32,bytes32,(bytes32,bytes32,uint256,uint8))")
DEPOSIT_TOPIC = event_topic(DEPOSIT_SIG)
FILL_TOPIC = event_topic(FILL_SIG)

# (chain, token address) -> (symbol, decimals). USDC.e is treated as USDC (same unit).
TOKENS = {
    (ETHEREUM, "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"): ("WETH", 18),
    (ETHEREUM, "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"): ("USDC", 6),
    (ETHEREUM, "0xdac17f958d2ee523a2206206994597c13d831ec7"): ("USDT", 6),
    (ETHEREUM, "0x6b175474e89094c44da98b954eedeac495271d0f"): ("DAI", 18),
    (ETHEREUM, "0x2260fac5e5542a773aa44fbcfedf7c193bc2c599"): ("WBTC", 8),
    (ARBITRUM, "0x82af49447d8a07e3bd95bd0d56f35241523fbab1"): ("WETH", 18),
    (ARBITRUM, "0xaf88d065e77c8cc2239327c5edb3a432268e5831"): ("USDC", 6),
    (ARBITRUM, "0xff970a61a04b1ca14834a43f5de4533ebddb5cc8"): ("USDC", 6),
    (ARBITRUM, "0xfd086bc7cd5c481dcc9c85ebe478a1c0b69fcbb9"): ("USDT", 6),
    (ARBITRUM, "0xda10009cbd5d07dd0cecc66161fc93d7c9000da1"): ("DAI", 18),
    (ARBITRUM, "0x2f2a2543b76a4166549f7aab2e75bef0aefc5b0f"): ("WBTC", 8),
}


def _words(data_hex: str):
    data = data_hex[2:] if data_hex.startswith("0x") else data_hex
    return [data[i:i + 64] for i in range(0, len(data), 64)]


def _addr(word: str) -> str:
    return "0x" + word[-40:].lower()


def _uint(word: str) -> int:
    return int(word, 16)


def token_info(chain: int, address: str):
    return TOKENS.get((chain, address.lower()))


def decode_deposit(log: dict) -> dict:
    t, w = log["topics"], _words(log["data"])
    return {
        "tx": log["transactionHash"], "log_index": int(log["logIndex"], 16),
        "block": int(log["blockNumber"], 16), "ts": int(log["blockTimestamp"], 16),
        "destination_chain": _uint(t[1]), "deposit_id": _uint(t[2]), "depositor": _addr(t[3]),
        "input_token": _addr(w[0]), "output_token": _addr(w[1]),
        "input_amount": _uint(w[2]), "output_amount": _uint(w[3]),
        "quote_ts": _uint(w[4]), "fill_deadline": _uint(w[5]),
        "recipient": _addr(w[7]), "exclusive_relayer": _addr(w[8]),
    }


def decode_fill(log: dict) -> dict:
    t, w = log["topics"], _words(log["data"])
    return {
        "tx": log["transactionHash"], "log_index": int(log["logIndex"], 16),
        "block": int(log["blockNumber"], 16), "ts": int(log["blockTimestamp"], 16),
        "origin_chain": _uint(t[1]), "deposit_id": _uint(t[2]), "relayer": _addr(t[3]),
        "input_token": _addr(w[0]), "output_token": _addr(w[1]),
        "input_amount": _uint(w[2]), "output_amount": _uint(w[3]),
        "repayment_chain": _uint(w[4]), "depositor": _addr(w[8]), "recipient": _addr(w[9]),
        "updated_recipient": _addr(w[11]), "updated_output_amount": _uint(w[13]),
        "fill_type": _uint(w[14]),
    }
