# Executor-Proxy

- **Address:** `0x3ebD570ed38B1b3b4BC886999fcF507e9D584859`  (bsc, chainid 56)
- **Graph role:** DEPENDENCY (delivery liveness)
- **Direction:** DOWNSTREAM dependency (the target leans on it)
- **Verified source:** yes
- **Compiler:** v0.8.10+commit.fc410830
- **Source files:** 8 (see `src-tree/`)
- **Implementation (per Etherscan):** `0x43c672dc0dd3c9f7a841a2712ec8d4a9c22ddda2`

**Why it is in the trust graph:**

Configured LayerZero Executor (OptimizedTransparentUpgradeableProxy) that executes lzReceive on the destination. Liveness role in the send path.

> See [MAP.md](../../../MAP.md) for how this fits the whole graph and
> [live-state/](../../../live-state/) for its current on-chain state.
