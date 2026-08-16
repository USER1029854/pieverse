# multisig-SafeProxy

- **Address:** `0xFA990268D84EC8C4ee792B15E607C872168482Fb`  (bsc, chainid 56)
- **Graph role:** AUTHORITY: multisig
- **Direction:** UPSTREAM authority (holds power over the target)
- **Verified source:** yes
- **Compiler:** v0.7.6+commit.7338295f
- **Source files:** 1 (see `src-tree/`)
- **Implementation (per Etherscan):** `0x29fcb43b46531bca003ddc8fcb67ffe91900c762`

**Why it is in the trust graph:**

The 'multisig' state var. Controls setWhitelisted and setTransferAllowedTime (transfer timelock). Gnosis SafeL2 v1.4.1, 4-of-6.

> See [MAP.md](../../../MAP.md) for how this fits the whole graph and
> [live-state/](../../../live-state/) for its current on-chain state.
