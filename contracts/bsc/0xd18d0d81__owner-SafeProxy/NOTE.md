# owner-SafeProxy

- **Address:** `0xd18d0d81b640ec77dAda51eA2178659e835caaa5`  (bsc, chainid 56)
- **Graph role:** AUTHORITY: owner
- **Direction:** UPSTREAM authority (holds power over the target)
- **Verified source:** yes
- **Compiler:** v0.7.6+commit.7338295f
- **Source files:** 1 (see `src-tree/`)
- **Implementation (per Etherscan):** `0x29fcb43b46531bca003ddc8fcb67ffe91900c762`

**Why it is in the trust graph:**

Ownable owner of the target. Holds setMinter (grant mint), syncSupplyAllChains (reset the cross-chain cap), setPeer/setDelegate (LayerZero trust config). Gnosis SafeL2 v1.4.1, 2-of-3. Also the LayerZero delegate.

> See [MAP.md](../../../MAP.md) for how this fits the whole graph and
> [live-state/](../../../live-state/) for its current on-chain state.
