# ReceiveUln302

- **Address:** `0xB217266c3A98C8B2709Ee26836C98cf12f6cCEC1`  (bsc, chainid 56)
- **Graph role:** DEPENDENCY + AUTHORITY (mint delivery)
- **Direction:** BOTH (dependency and authority)
- **Verified source:** yes
- **Compiler:** v0.8.22+commit.4fc1097e
- **Source files:** 19 (see `src-tree/`)

**Why it is in the trust graph:**

Explicitly-configured receive message library for srcEid 30101 (Ethereum). Verifies DVN attestations that authorize commit/delivery -> _credit -> _mint. Canonical LayerZero ReceiveUln302.

> See [MAP.md](../../../MAP.md) for how this fits the whole graph and
> [live-state/](../../../live-state/) for its current on-chain state.
