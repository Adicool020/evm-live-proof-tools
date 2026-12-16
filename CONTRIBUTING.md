# Contributing

Issues and pull requests are welcome.

- Keep the tools dependency-free (Python standard library only).
- Keep them read-only: no code path may send a transaction, deploy a
  contract, or handle a private key.
- Add a test for every behavior change and run
  `python3 -m unittest discover -s tests -v` before opening a pull request.
- Examples must use test addresses and public RPC endpoints only. Never
  commit keys, tokens, or real user data.
