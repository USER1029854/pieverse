# LayerZero-EndpointV2

- **Address:** `0x1a44076050125825900e736c501f859c50fE728c`  (bsc, chainid 56)
- **Graph role:** DEPENDENCY + AUTHORITY (mint delivery)
- **Direction:** BOTH (dependency and authority)
- **Verified source:** yes
- **Compiler:** v0.8.22+commit.4fc1097e
- **Source files:** 27 (see `src-tree/`)

**Why it is in the trust graph:**

The LayerZero endpoint the OFT sends through and receives from. Delivers cross-chain messages whose delivery triggers _credit -> _mint on BSC. Canonical LayerZero V2 EndpointV2 (eid 30102).

> See [MAP.md](../../../MAP.md) for how this fits the whole graph and
> [live-state/](../../../live-state/) for its current on-chain state.
