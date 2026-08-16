# Trust-Graph Map — Pieverse Token (PIEVERSE)

**Target:** `0x0e63b9c287e32a05e6b9ab8ee8df88a2760225a9` — `PieverseOFT` on **BNB Smart Chain (chainid 56)**
**As of:** BSC block ~116,226,412 / 2026‑08‑16 (all live-state reads carry their own block stamp).

This document explains the whole graph an auditor must reason about and points to where every
contract's code lives in this repo. Nothing here judges exploitability; it maps what exists.

> **Reading order:** this map → [`live-state/`](live-state/) (who holds what *right now*) →
> [`INTEGRITY.md`](INTEGRITY.md) (is the surrounding code what it claims) →
> [`UNRESOLVED.md`](UNRESOLVED.md) (what could not be pinned down).

---

## 0. One-paragraph orientation

`PieverseOFT` is a LayerZero **OFT** (omnichain fungible token) deployed at the **same address on
BNB Chain and Ethereum**, with a small **bespoke layer** (`src/PieverseOFT.sol`, ~200 lines) bolted
onto stock LayerZero + OpenZeppelin bases. The bespoke layer adds: an owner-gated `mint`, a
cross-chain supply-cap counter (`supplyAllChains`) that the owner can set to any value
(`syncSupplyAllChains`), a minter set, a multisig-gated whitelist, and a transfer timelock. The
inherited bases are **byte-identical to real upstream** (see INTEGRITY.md), so the *only* code that
behaves unusually is the ~200-line bespoke file. The interesting part of the graph is therefore not
the target's dependencies (they are all canonical LayerZero/Safe infrastructure) but the
**authorities over it**: a 2-of-3 Safe that can reset the cap and grant minting, the same 2-of-3
group controlling the Ethereum twin (which can mint-by-bridge onto BSC), and the LayerZero DVN
attestation path that authorizes cross-chain mints.

---

## 1. The graph at a glance

```mermaid
graph TD
    subgraph OFFCHAIN["OFF-CHAIN (no bytecode — see §5)"]
      SIGKEYS["3 signer keys behind the 2-of-3 owner authority"]
      DVNOPS["2 DVN operator sets (each 2-of-3 off-chain signers)"]
      EXECOP["LayerZero Executor operator (liveness)"]
    end

    subgraph BSC["BNB Smart Chain (chainid 56)"]
      T["<b>TARGET: PieverseOFT</b><br/>0x0e63…25a9"]
      OWN["owner Safe (2/3)<br/>0xd18d…aaa5"]
      MS["multisig Safe (4/6)<br/>0xFA99…82Fb"]
      EP["LZ EndpointV2<br/>0x1a44…728c"]
      RUL["ReceiveUln302<br/>0xB217…cEC1"]
      SUL["SendUln302<br/>0x9F8C…23DE"]
      DVN1["DVN VerifierNetwork<br/>0xD56e…c7cc (2/3)"]
      DVN2["DVN (LZ Labs)<br/>0xfD68…15f0 (2/3)"]
      EXEC["Executor proxy→impl<br/>0x3ebD…4859"]
      SAFEIMP["SafeL2 v1.4.1 singleton<br/>0x29fc…C762"]
    end

    subgraph ETH["Ethereum mainnet (chainid 1)"]
      TWIN["PieverseOFT twin (peer)<br/>0x0e63…25a9"]
      EOWN["ETH owner Safe (2/3)<br/>0x1B24…ae2c"]
    end

    %% downstream (target leans on)
    T -->|"send() / lzReceive via"| EP
    EP --> SUL & RUL
    RUL -->|"requires attestation from"| DVN1 & DVN2
    EP --> EXEC
    OWN & MS -.->|delegatecall logic| SAFEIMP

    %% upstream (power over target)
    OWN ==>|"setMinter, syncSupplyAllChains,<br/>setPeer, setDelegate"| T
    MS ==>|"setWhitelisted,<br/>setTransferAllowedTime"| T
    TWIN ==>|"trusted peer: its message is<br/>delivered as a MINT on BSC"| T
    EOWN ==>|"controls the twin"| TWIN
    DVN1 & DVN2 ==>|"attestation authorizes the mint"| T

    %% off-chain
    SIGKEYS -.-> OWN
    SIGKEYS -.-> EOWN
    DVNOPS -.-> DVN1
    DVNOPS -.-> DVN2
    EXECOP -.-> EXEC

    classDef target fill:#c0392b,stroke:#000,color:#fff;
    classDef auth fill:#e67e22,stroke:#000,color:#fff;
    classDef off fill:#7f8c8d,stroke:#000,color:#fff,stroke-dasharray:4;
    class T target;
    class OWN,MS,TWIN,EOWN,DVN1,DVN2 auth;
    class SIGKEYS,DVNOPS,EXECOP off;
```

Solid arrows = the target *depends on* (downstream). Bold arrows = *power over* the target (upstream).
Dashed = off-chain.

---

## 2. The target

| | |
|---|---|
| Contract | `PieverseOFT` (verified) |
| Address | `0x0e63b9c287e32a05e6b9ab8ee8df88a2760225a9` (BSC) |
| Code in repo | [`contracts/bsc/0x0E63B9C2__PieverseOFT/`](contracts/bsc/0x0E63B9C2__PieverseOFT/) |
| Bespoke logic | [`…/src-tree/src/PieverseOFT.sol`](contracts/bsc/0x0E63B9C2__PieverseOFT/src-tree/src/PieverseOFT.sol) — the **only** non-upstream file |
| Base | LayerZero `OFT` → `OFTCore`/`OApp*` + OpenZeppelin `ERC20`/`Ownable` |
| Compiler | v0.8.25, optimizer 1000 runs, EVM cancun |

**State variables that define the trust surface** (from `PieverseOFT.sol` + `OAppCore`):
`owner` (Ownable), `multisig`, `isMinter[]`, `isWhitelisted[]`, `supplyAllChains`,
`transferAllowedTime`/`ETA`, `endpoint` (immutable), `peers[eid]`, LZ `delegate`.
There is **no** treasury / router / oracle / fee-recipient address in the bespoke code — the only
external contract the target's own code reaches is the **LayerZero endpoint** (via the OApp base).
Every other node in the graph is either an *authority* over the target or part of the LayerZero
message plumbing the endpoint fans out to.

**The mint surface (why the rest of the graph matters):**
1. `mint(to, amount)` — any `isMinter` caller, capped by `amount <= MAX_SUPPLY - supplyAllChains`.
2. Cross-chain receive — `lzReceive → _credit → _mint` mints on BSC when a message from the ETH peer
   is delivered. During the (now-elapsed) restricted period this also required `isMinter[endpoint]`;
   post-`transferAllowedTime` the mint branch of `_update` no longer checks anything.
3. `syncSupplyAllChains(newSupply)` — owner sets the cap counter to any value ≤ MAX_SUPPLY,
   **decoupled from real balances**, which re-opens headroom for (1).

---

## 3. Downstream — what the target leans on

All downstream nodes are **canonical, verified LayerZero infrastructure** (integrity §address-canonicality).
The target stores/points to none of them directly except the immutable `endpoint`; the rest are the
security stack the endpoint uses for **this OApp's** ETH↔BSC pathway (read live from the endpoint).

| Node | Address | Code in repo | Why it's in the graph |
|---|---|---|---|
| LayerZero **EndpointV2** | `0x1a44…728c` | [`contracts/bsc/0x1a440760__LayerZero-EndpointV2/`](contracts/bsc/0x1a440760__LayerZero-EndpointV2/) | The endpoint the OFT sends through and receives from. **Receiving a message triggers `_credit → _mint` on BSC.** eid 30102. |
| **ReceiveUln302** | `0xB217…cEC1` | [`contracts/bsc/0xB217266c__ReceiveUln302/`](contracts/bsc/0xB217266c__ReceiveUln302/) | Configured receive library for srcEid 30101 (ETH). Verifies DVN attestations that gate commit/delivery → mint. |
| **SendUln302** | `0x9F8C…23DE` | [`contracts/bsc/0x9F8C645f__SendUln302/`](contracts/bsc/0x9F8C645f__SendUln302/) | Configured send library for dstEid 30101. |
| DVN **VerifierNetwork** | `0xD56e…c7cc` | [`contracts/bsc/0xD56e4eAb__DVN-VerifierNetwork/`](contracts/bsc/0xD56e4eAb__DVN-VerifierNetwork/) | **Required DVN #1** (quorum 2 of 3 signers). Both required DVNs must attest for a message to become deliverable. |
| DVN (**LZ Labs**) | `0xfD68…15f0` | [`contracts/bsc/0xfD6865c8__DVN/`](contracts/bsc/0xfD6865c8__DVN/) | **Required DVN #2** (quorum 2 of 3 signers). |
| **Executor** (proxy→impl) | `0x3ebD…4859` → `0x43C6…dDda2` | [`…__Executor-Proxy/`](contracts/bsc/0x3ebD570e__Executor-Proxy/) · [`…__Executor-Impl/`](contracts/bsc/0x43C672dC__Executor-Impl/) | Executes `lzReceive` on destination (delivery liveness). Proxy admin `0xA380…2d57` (LayerZero). |

Config values (libraries, DVN sets, confirmations, executor) are captured in
[`live-state/layerzero.json`](live-state/layerzero.json). The graph **stops growing** here on the
downstream side: these are shared LayerZero contracts, controlled by LayerZero (`0xEFAC…1350`), and
treated as a named shared-infrastructure boundary rather than recursed into LayerZero's own
governance (see UNRESOLVED §LayerZero-governance).

---

## 4. Upstream — what holds power over the target

This is where the risk concentrates. "Who can mint it, move it, or change the rules it runs by?"

### 4.1 `owner` — the dangerous authority
| | |
|---|---|
| Address | `0xd18d0d81b640ec77dAda51eA2178659e835caaa5` |
| Type | **Gnosis SafeL2 v1.4.1, threshold 2 of 3** |
| Code | proxy [`contracts/bsc/0xd18d0d81__owner-SafeProxy/`](contracts/bsc/0xd18d0d81__owner-SafeProxy/) → singleton [`0x29fcB43b__SafeL2-singleton-v1.4.1/`](contracts/bsc/0x29fcB43b__SafeL2-singleton-v1.4.1/) |
| Powers over target | `setMinter` (grant/revoke mint to **any** address), `syncSupplyAllChains` (**reset the cap counter to any value**), `setPeer` (set the trusted cross-chain source), `setDelegate`, all LayerZero config, `transferOwnership`/`renounceOwnership`. Also **is the LayerZero delegate**. |
| Owners (signers) | `0x7a37…4590` (EOA, deployer), `0x0772…3F61` (**EIP-7702 → MetaMask smart account** `0x63c0…E32B`), `0x48b8…f1e9` (EOA) |
| Modules / guard | **none / none** (no hidden module authority) — [`live-state/authorities.json`](live-state/authorities.json) |

Owner is **not renounced**. A 2-of-3 signature from this group can, against current state, call
`syncSupplyAllChains(0)` and `setMinter(x)` — **both proven to succeed** in
[`live-state/simulations.json`](live-state/simulations.json).

### 4.2 `multisig` — whitelist & timelock authority
| | |
|---|---|
| Address | `0xFA990268D84EC8C4ee792B15E607C872168482Fb` |
| Type | **Gnosis SafeL2 v1.4.1, threshold 4 of 6** |
| Code | proxy [`contracts/bsc/0xFA990268__multisig-SafeProxy/`](contracts/bsc/0xFA990268__multisig-SafeProxy/) → same singleton `0x29fc…C762` |
| Powers over target | `setWhitelisted`, `setTransferAllowedTime` (bounded by a +1‑day grace `ETA`). Cannot mint or touch supply. |
| Owners | the three owner-Safe signers **plus** `0x9C99…215f`, `0x6770…4a1C`, `0x5F1B…02d1` |

### 4.3 Minters
No standing minter exists among any identified principal (owner Safe, multisig Safe, deployer, all
six signers, ETH owner) — each returns `isMinter == false` on direct call. The constructor grants
`isMinter[initial owner]=true`; that grant has since been toggled off (the ETH twin shows exactly
this pattern in its logs). **The practical minter authority is the owner Safe**, which can re-grant
mint to any address at will. A fully exhaustive enumeration of every address *ever* granted
`isMinter` on BSC needs `MinterUpdated` logs — see UNRESOLVED §bsc-event-logs.

### 4.4 The Ethereum twin — a cross-chain authority over BSC supply
| | |
|---|---|
| Address | `0x0e63b9c287e32a05e6b9ab8ee8df88a2760225a9` (Ethereum mainnet) — the **only** configured peer (eid 30101) |
| Code | [`contracts/ethereum/0x0E63B9C2__PieverseOFT-ETH-twin/`](contracts/ethereum/0x0E63B9C2__PieverseOFT-ETH-twin/) — **source byte-identical** to the BSC target |
| Why upstream | As the trusted LayerZero peer, a message it originates is delivered on BSC as a **mint** (`_credit`). It holds ~909M of the ~1B supply. Whoever controls it controls a mint faucet into BSC (subject to the DVN attestation path). |
| Its owner | **ETH Safe `0x1B24…ae2c`, 2 of 3, the *same three signers* as the BSC owner Safe** → [`contracts/ethereum/0x1B24eea1__eth-owner-SafeProxy/`](contracts/ethereum/0x1B24eea1__eth-owner-SafeProxy/) |
| Its multisig | `0x7a37…4590` — a **bare EOA** (the deployer), not a Safe (asymmetry vs BSC) |

So the **same 2-of-3 group** holds the top authority on both chains. Ethereum-side state and history
(free to query) are in [`live-state/raw/eth_side.json`](live-state/raw/eth_side.json).

### 4.5 Shared Safe building blocks (authority-support)
| Node | Address | Code |
|---|---|---|
| SafeL2 v1.4.1 singleton (BSC owner+multisig logic) | `0x29fc…C762` | [`contracts/bsc/0x29fcB43b__SafeL2-singleton-v1.4.1/`](contracts/bsc/0x29fcB43b__SafeL2-singleton-v1.4.1/) |
| Safe v1.4.1 non-L2 singleton (ETH owner logic) | `0x4167…461a` | [`contracts/ethereum/0x41675C09__Safe-singleton-v1.4.1/`](contracts/ethereum/0x41675C09__Safe-singleton-v1.4.1/) |
| CompatibilityFallbackHandler | `0xfd07…Ec99` | [`contracts/bsc/0xfd0732Dc__CompatibilityFallbackHandler/`](contracts/bsc/0xfd0732Dc__CompatibilityFallbackHandler/) |
| MetaMask EIP7702StatelessDeleGator (signer `0x0772`'s 7702 code) | `0x63c0…E32B` | [`contracts/bsc/0x63c0c19a__EIP7702StatelessDeleGator/`](contracts/bsc/0x63c0c19a__EIP7702StatelessDeleGator/) |

---

## 5. Off-chain components in the trust path

These have no bytecode to read and no address to simulate. Each is named with the decision it
controls and the on-chain evidence that bounds it. Full detail in [`UNRESOLVED.md`](UNRESOLVED.md).

1. **DVN off-chain signer sets (×2).** The two required DVNs each verify a **2-of-3** signature from
   an off-chain operator set (`quorum()=2`, `signerSize()=3`) before attesting a cross-chain
   message. Their joint attestation is what turns an ETH-side `send` into a BSC-side **mint**. If
   both DVN operator sets were compromised/colluded, a message could in principle be attested without
   a matching ETH-side burn. Evidence: on-chain `quorum`/`signerSize` reads
   ([`live-state/layerzero.json`](live-state/layerzero.json)); the concrete signer addresses require
   DVN event logs (UNRESOLVED).
2. **Owner/ETH-owner Safe signer keys.** The 2-of-3 authority ultimately reduces to custody of three
   private keys; one (`0x0772`) is a MetaMask 7702 smart account. Key custody is off-chain.
3. **LayerZero Executor operator.** Off-chain party that calls `lzReceive` to deliver messages — a
   **liveness** role (can delay, not forge, given the DVN gate).

---

## 6. Live-state highlights (full data in `live-state/`)

- `supplyAllChains` (BSC) = **990,165,658.94** against `MAX_SUPPLY` = 1,000,000,000 (**99.0 % "used")**,
  while real BSC `totalSupply` = **90,724,345.47**. The counter is decoupled from balances.
- `syncSupplyAllChains(0)` **from the owner Safe → SUCCESS** (simulated on live state) — resets the
  cap counter, restoring ~1B of mint headroom for `mint()`. `setMinter(anyone)` from owner → SUCCESS.
- Every state-changing entrypoint called from an arbitrary unprivileged address **reverts** with the
  expected guard ([`live-state/simulations.json`](live-state/simulations.json)).
- Transfers are **open** (`areTransfersAllowed=true`; `transferAllowedTime` 2025‑11‑14 is past),
  so the whitelist/timelock layer is currently inert — the only barrier on `transfer` is balance.
- ETH twin: `totalSupply` ≈ 909.3M, its `supplyAllChains` ≈ 999.4M. BSC+ETH real supply ≈ 1.0B ≈ cap.

---

## 7. Complete contract index

Every reached contract, where its code lives, and its direction in the graph. Machine-readable copy:
[`live-state/contract_manifest.json`](live-state/contract_manifest.json).

| Chain | Address | Name | Dir | Path |
|---|---|---|---|---|
| BSC | `0x0e63…25a9` | PieverseOFT **(TARGET)** | target | `contracts/bsc/0x0E63B9C2__PieverseOFT/` |
| BSC | `0xd18d…aaa5` | owner Safe (2/3) | up | `contracts/bsc/0xd18d0d81__owner-SafeProxy/` |
| BSC | `0xFA99…82Fb` | multisig Safe (4/6) | up | `contracts/bsc/0xFA990268__multisig-SafeProxy/` |
| BSC | `0x29fc…C762` | SafeL2 v1.4.1 singleton | up | `contracts/bsc/0x29fcB43b__SafeL2-singleton-v1.4.1/` |
| BSC | `0xfd07…Ec99` | CompatibilityFallbackHandler | up | `contracts/bsc/0xfd0732Dc__CompatibilityFallbackHandler/` |
| BSC | `0x63c0…E32B` | EIP7702StatelessDeleGator | up | `contracts/bsc/0x63c0c19a__EIP7702StatelessDeleGator/` |
| BSC | `0x1a44…728c` | LayerZero EndpointV2 | both | `contracts/bsc/0x1a440760__LayerZero-EndpointV2/` |
| BSC | `0x9F8C…23DE` | SendUln302 | down | `contracts/bsc/0x9F8C645f__SendUln302/` |
| BSC | `0xB217…cEC1` | ReceiveUln302 | both | `contracts/bsc/0xB217266c__ReceiveUln302/` |
| BSC | `0xD56e…c7cc` | DVN VerifierNetwork | both | `contracts/bsc/0xD56e4eAb__DVN-VerifierNetwork/` |
| BSC | `0xfD68…15f0` | DVN (LZ Labs) | both | `contracts/bsc/0xfD6865c8__DVN/` |
| BSC | `0x3ebD…4859` | Executor (proxy) | down | `contracts/bsc/0x3ebD570e__Executor-Proxy/` |
| BSC | `0x43C6…dDda2` | Executor (impl) | down | `contracts/bsc/0x43C672dC__Executor-Impl/` |
| ETH | `0x0e63…25a9` | PieverseOFT twin (peer) | up | `contracts/ethereum/0x0E63B9C2__PieverseOFT-ETH-twin/` |
| ETH | `0x1B24…ae2c` | ETH owner Safe (2/3) | up | `contracts/ethereum/0x1B24eea1__eth-owner-SafeProxy/` |
| ETH | `0x4167…461a` | Safe v1.4.1 non-L2 singleton | up | `contracts/ethereum/0x41675C09__Safe-singleton-v1.4.1/` |

**Graph size:** 17 distinct contracts (13 BSC + 3 ETH + 1 twin address shared). This is small because
the target genuinely reaches little: one bespoke file over stock bases, one LayerZero endpoint, one
peer, two Safes. That is the complete graph — not a truncation.

---

## 8. Scoping note — the trading pool (value venue, not a graph node)

The token trades in a **PancakeSwap Infinity CL** pool (~$1.86M liquidity per the discovery step).
It is recorded here because it is where the mapped mint authority's **value-at-risk is realized** —
the owner Safe can `setMinter`→`mint` (after `syncSupplyAllChains` re-opens headroom) and sell into
this pool — **but the pool is deliberately *not* a node in the trust graph**, for two concrete
reasons:

1. **The token's code never references it** — no downstream edge. `PieverseOFT` stores/reads/calls no
   AMM, router, or pool address (only its LayerZero endpoint and the `multisig`). Nothing to follow.
2. **The pool has no power over the token** — no upstream edge. It cannot mint, pause, or reconfigure
   the token; it is an ordinary holder. "What can drain the pool" resolves entirely to authorities
   already mapped in §4 (the mint powers), not to any pool-side contract.

PancakeSwap Infinity is moreover a **canonical singleton-`PoolManager` AMM**: individual pools are
not standalone token-holding contracts but internal accounting inside the shared manager, so there is
no per-pool contract to save and no on-chain "pool balance" to reconcile against a claim beyond the
off-chain liquidity figure already provided. Mapping PancakeSwap's canonical contract suite would be
scope unrelated to *this token's* trust graph. Flagged here so the omission is a stated boundary, not
a silent gap (see also UNRESOLVED, "Not unresolved").
