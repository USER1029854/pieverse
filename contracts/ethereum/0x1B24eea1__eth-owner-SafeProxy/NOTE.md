# eth-owner-SafeProxy

- **Address:** `0x1B24eea1585375ab78efA5baAF4111B83bdCae2c`  (ethereum, chainid 1)
- **Graph role:** AUTHORITY: ETH owner
- **Direction:** UPSTREAM authority (holds power over the target)
- **Verified source:** yes
- **Compiler:** v0.7.6+commit.7338295f
- **Source files:** 1 (see `src-tree/`)
- **Implementation (per Etherscan):** `0x41675c099f32341bf84bfc5382af534df5c7461a`

**Why it is in the trust graph:**

Owner of the ETH twin. Can mint on ETH and bridge to BSC (burn-on-ETH/mint-on-BSC), and can reset the ETH cap. Gnosis Safe v1.4.1, 2-of-3 with the SAME 3 signers as the BSC owner Safe.

> See [MAP.md](../../../MAP.md) for how this fits the whole graph and
> [live-state/](../../../live-state/) for its current on-chain state.
