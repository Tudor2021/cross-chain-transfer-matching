"""Minimal JSON-RPC client (standard library only) with retries and several public endpoints."""

import json
import time
import urllib.error
import urllib.request

ENDPOINTS = {
    1: ["https://ethereum-rpc.publicnode.com"],
    42161: ["https://arb1.arbitrum.io/rpc", "https://arbitrum-one-rpc.publicnode.com"],
}

# Public nodes that also serve eth_getLogs for older blocks (max. 50 blocks per request).
# publicnode treats those as "archive requests" and asks for a token.
LOG_ENDPOINTS = {
    1: (["https://ethereum-public.nodies.app", "https://eth-pokt.nodies.app"], 50),
    42161: (ENDPOINTS[42161], 100_000),
}


BLOCK_TIME = {1: 12.0, 42161: 0.25}   # seconds, approximate


class RpcError(RuntimeError):
    pass


class Rpc:
    def __init__(self, chain_id: int, endpoints=None, retries: int = 6, pause: float = 0.2):
        self.chain_id = chain_id
        self.endpoints = list(endpoints or ENDPOINTS[chain_id])
        self.retries = retries
        self.pause = pause
        self._id = 0

    def call(self, method: str, params: list):
        last = None
        for attempt in range(self.retries):
            url = self.endpoints[attempt % len(self.endpoints)]
            self._id += 1
            body = json.dumps({"jsonrpc": "2.0", "id": self._id, "method": method,
                               "params": params}).encode()
            req = urllib.request.Request(url, data=body, headers={
                "Content-Type": "application/json", "User-Agent": "research-script/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=90) as resp:
                    out = json.loads(resp.read())
                if "error" in out:
                    last = out["error"]
                else:
                    time.sleep(self.pause)
                    return out["result"]
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
                last = e
            time.sleep(1.5 * (attempt + 1))
        raise RpcError(f"{method} failed on chain {self.chain_id}: {last}")

    def block_number(self) -> int:
        return int(self.call("eth_blockNumber", []), 16)

    def block_timestamp(self, number: int) -> int:
        blk = self.call("eth_getBlockByNumber", [hex(number), False])
        return int(blk["timestamp"], 16)

    def block_timestamps(self, numbers, batch: int = 50) -> dict:
        """Timestamps of several blocks, using batched JSON-RPC requests."""
        out, numbers = {}, sorted(set(numbers))
        for i in range(0, len(numbers), batch):
            part = numbers[i:i + batch]
            for attempt in range(self.retries):
                url = self.endpoints[attempt % len(self.endpoints)]
                body = json.dumps([{"jsonrpc": "2.0", "id": n, "method": "eth_getBlockByNumber",
                                    "params": [hex(n), False]} for n in part]).encode()
                req = urllib.request.Request(url, data=body, headers={
                    "Content-Type": "application/json", "User-Agent": "research-script/1.0"})
                try:
                    with urllib.request.urlopen(req, timeout=90) as resp:
                        res = json.loads(resp.read())
                    got = {r["id"]: int(r["result"]["timestamp"], 16) for r in res
                           if isinstance(r, dict) and r.get("result")}
                    if len(got) == len(part):
                        out.update(got)
                        break
                except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, TypeError):
                    pass
                time.sleep(1.5 * (attempt + 1))
            else:
                raise RpcError(f"batch timestamps failed on chain {self.chain_id}")
            time.sleep(self.pause)
        return out

    def block_at_or_after(self, ts: int) -> int:
        """First block with timestamp >= ts (binary search).

        The lower bound is estimated from the average block time, to avoid very old blocks
        (on Arbitrum, those from before Nitro respond very slowly).
        """
        hi = self.block_number()
        now = self.block_timestamp(hi)
        span = 2 * max(0, now - ts) / BLOCK_TIME[self.chain_id] + 1000
        lo = max(1, hi - int(span))
        while lo > 1 and self.block_timestamp(lo) >= ts:
            span *= 2
            lo = max(1, hi - int(span))
        while lo < hi:
            mid = (lo + hi) // 2
            if self.block_timestamp(mid) < ts:
                lo = mid + 1
            else:
                hi = mid
        return lo

    def get_logs(self, address: str, topics: list, start: int, end: int, chunk: int):
        """Downloads the logs in chunks; halves the chunk if the endpoint refuses the range."""
        logs, cur = [], start
        while cur <= end:
            stop = min(cur + chunk - 1, end)
            try:
                logs += self.call("eth_getLogs", [{"address": address, "topics": topics,
                                                   "fromBlock": hex(cur), "toBlock": hex(stop)}])
                cur = stop + 1
            except RpcError:
                if chunk <= 10:
                    raise
                chunk //= 2
        return logs
