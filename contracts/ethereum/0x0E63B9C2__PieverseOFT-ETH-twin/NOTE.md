# PieverseOFT-ETH-twin

- **Address:** `0x0E63B9C287E32A05E6b9AB8ee8dF88A2760225A9`  (ethereum, chainid 1)
- **Graph role:** AUTHORITY (cross-chain peer)
- **Direction:** UPSTREAM authority (holds power over the target)
- **Verified source:** yes
- **Compiler:** v0.8.25+commit.b61c2a91
- **Source files:** 40 (see `src-tree/`)

**Why it is in the trust graph:**

The Ethereum-mainnet deployment of the same token at the same address; the ONLY configured peer (eid 30101). As the trusted peer, a message it originates is delivered as a MINT on BSC. Source tree is byte-identical to the BSC target. Holds ~909M supply; controls ~90% of tokens.

> See [MAP.md](../../../MAP.md) for how this fits the whole graph and
> [live-state/](../../../live-state/) for its current on-chain state.
