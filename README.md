# EVM Live Proof Tools

Small, dependency-free tools for verifying EVM security findings against a
live chain instead of trusting a local mock.

A local mock assumes standard EVM semantics. Real chains deviate: custom
precompiles, non-standard `DELEGATECALL` rules, L2-specific logic. A finding
whose decisive step was only proven in a mock can collapse the moment it is
checked against the real chain. These tools make the live check cheap,
read-only, and repeatable.

## Tools

### `live_call.py` — read-only `eth_call` probe

Sends only `eth_chainId`, `eth_blockNumber`, and `eth_call`. No transaction,
no deployment, no private key, no funds. `eth_call` executes against a
throwaway copy of chain state, so state overrides can place probe code at an
address without deploying anything on-chain.

```bash
python3 src/evm_live_proof/live_call.py --rpc https://rpc.tempo.xyz --chain-id --block-number
python3 src/evm_live_proof/live_call.py --rpc <RPC> --to <address> --data <calldata>
python3 src/evm_live_proof/live_call.py --rpc <RPC> --to <address> --data 0x --overrides overrides.json
python3 src/evm_live_proof/live_call.py --rpc <RPC> --spec examples/spec.json
```

Output is JSON. A revert is reported as data, not a tool failure, because the
revert payload is often the evidence.

### `ecrecover.py` — pure-Python keccak-256 + signature recovery

Verifies `personal_sign` signatures with no dependencies, for environments
where `pysha3` or `pycryptodome` are unavailable.

```bash
python3 src/evm_live_proof/ecrecover.py "<message>" <signature-hex> <expected-address>
```

## Why

These tools were built during real bug bounty work after a finding that
passed in a local Foundry mock was refuted by a live simulation: the target
chain rejected every `DELEGATECALL` to its precompiles, behavior the mock
could not reproduce because it did not implement those precompiles at all.
The report was withdrawn. The lesson became a rule, and the rule became this
repo: prove chain semantics live, with a control call that must succeed next
to the path under test.

See [docs/seven-gates.md](docs/seven-gates.md) for the falsification checklist
these tools support.

## Safety

- Read-only by construction. There is no code path that sends a transaction.
- No keys, no funds, no victim accounts, no production user data.
- Use only against chains and contracts you are authorized to test, and
  respect each program's scope and rate limits.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT. See [LICENSE](LICENSE).
