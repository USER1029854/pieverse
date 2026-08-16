# SafeL2-singleton-v1.4.1

- **Address:** `0x29fcB43b46531BcA003ddC8FCB67FFE91900C762`  (bsc, chainid 56)
- **Graph role:** AUTHORITY-impl (shared)
- **Direction:** UPSTREAM authority (holds power over the target)
- **Verified source:** yes
- **Compiler:** v0.7.6+commit.7338295f
- **Source files:** 17 (see `src-tree/`)

**Why it is in the trust graph:**

Implementation/singleton behind BOTH the owner and multisig Safe proxies. The real logic that executes owner/multisig transactions. Canonical Safe (SafeL2) v1.4.1.

> See [MAP.md](../../../MAP.md) for how this fits the whole graph and
> [live-state/](../../../live-state/) for its current on-chain state.
