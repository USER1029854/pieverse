# Pieverse Token (PIEVERSE) — audit source-and-trust-graph repository

A self-contained, audit-ready snapshot of the **Pieverse Token** and **every contract that bears on
its security**, resolved in both directions of its trust graph, with live on-chain state, empirical
behavior simulations, and integrity checks. Assembled so an auditor can read or compile the whole
graph without returning to a block explorer.

**This repo maps and preserves. It does not judge exploitability** — that is the next step. Its job
is to guarantee that when the audit opens it, nothing that matters is unread, unrecovered, or
unnamed.

---

## Target

| | |
|---|---|
| Token | **Pieverse Token** (`PIEVERSE`), 18 decimals |
| Type | LayerZero **OFT** (omnichain) + a ~200-line bespoke supply-cap / whitelist / timelock layer |
| Target address | **`0x0e63b9c287e32a05e6b9ab8ee8df88a2760225a9`** on **BNB Smart Chain** (chainid 56) |
| Also deployed | Same address on **Ethereum mainnet** (the LayerZero peer; source byte-identical) |
| Verification | Target and all 17 reached contracts are **source-verified** — no bytecode recovery was needed |

## Start here

1. **[`MAP.md`](MAP.md)** — the trust graph explained (downstream dependencies + upstream
   authorities + off-chain components), with a diagram and a pointer to every contract's code.
2. **[`live-state/`](live-state/)** — who holds which role, what's paused/live, proxy targets, pool
   supply vs. the claimed cap, and **[`simulations.json`](live-state/simulations.json)** (what an
   unprivileged caller can actually reach vs. what the owner Safe can, run against live state).
3. **[`INTEGRITY.md`](INTEGRITY.md)** — proof the inherited OZ/LayerZero bases are byte-identical to
   real upstream (so only the one bespoke file is "custom").
4. **[`UNRESOLVED.md`](UNRESOLVED.md)** — the explicit register of everything that could not be
   pinned down (history, off-chain actors, the LayerZero-governance boundary), each with what it
   hides and the evidence that bounds it.

## Layout

```
contracts/
  bsc/        <address>__<Name>/  src-tree/ (real .sol files) + metadata.json + abi.json
  ethereum/   ...
live-state/   token_state · authorities · layerzero · simulations · contract_manifest (+ raw/)
integrity/    report.json  (per-file upstream diff results)
tools/        the exact Python used to fetch/extract/simulate/integrity-check — reproducible
MAP.md · INTEGRITY.md · UNRESOLVED.md
```

Each `contracts/**/src-tree/` is the contract's actual verified source, laid out on its original
import paths so the graph reads and compiles as deployed.

## The graph in one breath

The bespoke code reaches almost nothing outward — one **LayerZero endpoint** (`0x1a44…728c`), which
fans out to canonical Send/Receive libraries, **two required DVNs** (each 2-of-3 off-chain signers)
and an executor; delivery of a cross-chain message is what **mints** on BSC. The weight is on the
**upstream** side: a **2-of-3 Gnosis Safe** (`0xd18d…aaa5`) owns the token and can `setMinter`,
reset the supply-cap counter via `syncSupplyAllChains`, and re-point the trusted peer; a **4-of-6
Safe** (`0xFA99…82Fb`) controls the whitelist/timelock; and the **Ethereum twin**, owned by a Safe
with the **same three signers**, can mint-by-bridge into BSC. 17 contracts total — small because the
system genuinely is.

## Key live-state facts (full data in `live-state/`)

- Supply-cap counter `supplyAllChains` = **990.2M / 1B (99%)** while real BSC `totalSupply` = **90.7M**
  — the counter is decoupled from balances.
- `syncSupplyAllChains(0)` and `setMinter(x)` **from the owner Safe succeed** against live state
  (simulated); every unprivileged state-changing call **reverts**.
- Owner is **not renounced**; transfers are **open** (timelock elapsed 2025-11-14).

## Reproducing

`tools/*.py` are standalone (Python 3 + `pip install eth-abi eth-utils eth-hash pycryptodome`). They
use Etherscan V2 (`getsourcecode`/`getabi`, free for the chains used) + public BSC/ETH JSON-RPC for
`eth_call`/state, and GitHub raw for the upstream integrity diffs. The one thing they can't do on
free infra is wide BSC `eth_getLogs` — see UNRESOLVED §1.

*Snapshot as of BSC block ~116,226,412 (2026-08-16). On-chain state can change after this block; the
owner Safe retains every power described here unless ownership is later renounced.*
