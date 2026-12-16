# Seven gates before a finding counts

A proof of concept that runs is not proof the finding is real. Run every
candidate through these gates. Fail any one and the finding is rejected or
downgraded, whatever its headline severity.

1. **Reproducible.** The PoC reproduces the exact failure deterministically,
   and the control case passes.
2. **Reachable by an unprivileged attacker.** No owner, admin, allowlist, or
   compromised third party in the path, unless the program scope explicitly
   covers that threat model.
3. **Concrete, quantified impact.** Loss stated in numbers: funds at risk,
   users affected, data exposed. Compute net gain in the real formulas;
   effects that cancel to zero are not findings.
4. **Not documented as intended.** Comments, specs, and audit reports checked
   for the exact behavior.
5. **Not already known.** Public reports, issues, and audit history searched
   by root cause and synonyms.
6. **Not a tool artifact.** Static-analysis hits traced manually to the
   user-facing effect.
7. **Live-chain semantics verified.** If the finding depends on
   chain-specific behavior (custom precompile, non-standard EVM, L2 logic),
   a local mock is not verification. Prove it against the live chain with a
   read-only simulation, a fork that executes the chain's precompiles, or the
   chain's own source and tests. `live_call.py` in this repo exists for this
   gate.

Only a finding that passes all seven gates gets scored. If a gate cannot be
checked, mark the finding unverified, write the exact live recipe, and do not
upgrade severity on speculation.
