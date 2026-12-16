# Security policy

These tools are read-only by construction: they send only `eth_chainId`,
`eth_blockNumber`, and `eth_call`, and they never handle private keys.

If you find a way a tool here could send a transaction, persist state
on-chain, or leak a credential, please open a GitHub issue with a minimal
reproduction. Do not include real keys or user data in the report.
