#!/usr/bin/env python3
"""live_call.py — read-only eth_call probe against any EVM RPC.

Built 11 Des 2026 after Across 001 was REFUTED live: a local Foundry mock
assumed standard EVM precompile semantics, but Tempo's custom EVM (evm2)
rejects all DELEGATECALLs to precompiles. The mock could not catch that;
only a live read-only simulation could. This tool makes that live check
reusable for any EVM chain.

SAFETY: only eth_chainId, eth_blockNumber and eth_call are ever sent.
No transaction, no deployment, no private key, no funds. eth_call executes
against a throwaway copy of chain state; nothing persists on-chain.
State overrides only inject code/data into that throwaway copy.

Stdlib only (urllib). Uses a browser-like User-Agent + retries because
some RPCs (Tempo) reset connections for Python-urllib's default UA.

Usage:
  live_call.py --rpc URL --chain-id
  live_call.py --rpc URL --block-number
  live_call.py --rpc URL --to 0x... --data 0x... [--from 0x...] [--value 0]
               [--block latest] [--overrides overrides.json]
  live_call.py --rpc URL --spec spec.json
    spec.json: {"calls": [{"name": "...", "to": "0x..", "data": "0x..",
                           "from": "0x..", "value": "0x0", "block": "latest",
                           "overrides": {"0x..": {"code": "0x.."}}}, ...]}

Exit 0 when every call returned (even if the call itself reverted — a
revert is data, not a tool failure). Exit 1 on transport/RPC errors.
Output is JSON on stdout.
"""

import argparse
import json
import sys
import time
import urllib.request
import urllib.error

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"


def rpc_call(rpc_url, method, params, retries=3):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    last_err = None
    for attempt in range(retries):
        req = urllib.request.Request(
            rpc_url, data=body,
            headers={"Content-Type": "application/json", "User-Agent": UA},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                out = json.loads(resp.read().decode())
            if "error" in out:
                return {"ok": False, "error": out["error"]}
            return {"ok": True, "result": out.get("result")}
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            last_err = e
            time.sleep(1.5 * (attempt + 1))
    return {"ok": False, "error": {"code": -1, "message": f"transport failed after {retries} tries: {last_err}"}}


def do_eth_call(rpc_url, call):
    tx = {"to": call["to"], "data": call.get("data", "0x")}
    if call.get("from"):
        tx["from"] = call["from"]
    if call.get("value") is not None:
        tx["value"] = call["value"]
    if call.get("gas"):
        tx["gas"] = call["gas"]
    block = call.get("block", "latest")
    params = [tx, block]
    if call.get("overrides"):
        params.append(call["overrides"])
    res = rpc_call(rpc_url, "eth_call", params)
    out = {"name": call.get("name", "call"), "to": call["to"], "data": tx["data"], "block": block}
    out.update(res)
    return out


def main():
    p = argparse.ArgumentParser(description="Read-only eth_call probe (no tx, no key, no funds).")
    p.add_argument("--rpc", required=True, help="JSON-RPC URL, e.g. https://rpc.tempo.xyz")
    p.add_argument("--chain-id", action="store_true")
    p.add_argument("--block-number", action="store_true")
    p.add_argument("--to", help="eth_call target address")
    p.add_argument("--data", default="0x", help="eth_call calldata")
    p.add_argument("--from", dest="from_addr", default=None)
    p.add_argument("--value", default=None)
    p.add_argument("--gas", default=None)
    p.add_argument("--block", default="latest")
    p.add_argument("--overrides", help="JSON file with eth_call state overrides")
    p.add_argument("--spec", help="JSON file with {\"calls\": [...]} to run in order")
    args = p.parse_args()

    results = []
    failed = False

    if args.chain_id:
        r = rpc_call(args.rpc, "eth_chainId", [])
        results.append({"name": "chainId", **r})
        failed |= not r["ok"]
    if args.block_number:
        r = rpc_call(args.rpc, "eth_blockNumber", [])
        results.append({"name": "blockNumber", **r})
        failed |= not r["ok"]
    if args.spec:
        with open(args.spec) as f:
            spec = json.load(f)
        for call in spec.get("calls", []):
            r = do_eth_call(args.rpc, call)
            results.append(r)
            failed |= not r["ok"]
    elif args.to:
        overrides = None
        if args.overrides:
            with open(args.overrides) as f:
                overrides = json.load(f)
        call = {"to": args.to, "data": args.data, "block": args.block,
                "from": args.from_addr, "value": args.value, "gas": args.gas,
                "overrides": overrides}
        r = do_eth_call(args.rpc, call)
        results.append(r)
        failed |= not r["ok"]

    if not results:
        p.error("nothing to do: pass --chain-id, --block-number, --to, or --spec")
    print(json.dumps({"rpc": args.rpc, "read_only": True, "results": results}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
