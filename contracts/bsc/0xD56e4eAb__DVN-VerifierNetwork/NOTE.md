# DVN-VerifierNetwork

- **Address:** `0xD56e4eAb23cb81f43168F9F45211Eb027b9aC7cc`  (bsc, chainid 56)
- **Graph role:** AUTHORITY (mint attestation)
- **Direction:** BOTH (dependency and authority)
- **Verified source:** yes
- **Compiler:** v0.8.19+commit.7dd6d404
- **Source files:** 31 (see `src-tree/`)

**Why it is in the trust graph:**

Required DVN #1 for the ETH->BSC receive path (quorum=2). Its on-chain quorum of off-chain signers attests messages; both required DVNs must attest for a message to be committed -> mint on BSC.

> See [MAP.md](../../../MAP.md) for how this fits the whole graph and
> [live-state/](../../../live-state/) for its current on-chain state.
