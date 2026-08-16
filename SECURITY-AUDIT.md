# Security Audit — Pieverse Token (PIEVERSE)

**Target:** `PieverseOFT` @ `0x0e63b9c287e32a05e6b9ab8ee8df88a2760225a9` (BNB Smart Chain) and its
byte-identical twin on Ethereum. **As of:** BSC block ~116,226,412 / 2026-08-16.
**Question answered:** can a hostile, unprivileged, well-resourced adversary (flash loans, many
addresses, atomic multi-step txs, hostile tokens, unlimited patience) **take value or seize control
they were not entitled to?**

## Verdict

**No unprivileged economic or unauthorized-access vulnerability was found in the on-chain code.**
The full externally-reachable surface (Artifact 1) and the state-composition space (Artifact 2) were
both exhausted. Every value-moving or power-granting path is gated by one of three guards that an
unprivileged caller cannot satisfy (`onlyOwner`, `msg.sender == multisig`, `isMinter[msg.sender]`),
or is the LayerZero endpoint-only receive path, or moves only the caller's own tokens
(`transfer`/`send`) conservation-preservingly.

The system's actual risk lives in two places that are **out of scope for this bar by the audit's own
rules, but must be stated so a clean on-chain result does not imply the system is trustless** — they
are covered in "Trust boundaries" below:
1. **The token is fully owner-trusted** (a 2-of-3 Safe can mint arbitrarily and reset the supply cap).
2. **Cross-chain mint integrity depends on off-chain LayerZero DVN attestation** that cannot be
   verified from the chain.

---

## 1. System model — what backs value, where it moves, who holds power

**What the token is.** An ERC-20 (OpenZeppelin v5.4.0) that is simultaneously a LayerZero **OFT**.
There is no collateral, vault, pool, oracle, or fee accumulator *inside* this contract — a unit of
PIEVERSE is backed by nothing but its own supply accounting. The contract holds **no external value**
and has **no sweep/claim/withdraw/settle function** (verified against the full 55-function ABI), so
the classic "unguarded little value-mover" class has no target here.

**Where value enters.** Three mint sources, all into the token's own supply:
- `mint()` — gated by `isMinter[msg.sender]` and the `supplyAllChains` cap.
- Cross-chain `_credit → _mint` on `lzReceive` — gated by the endpoint + trusted peer.
- Constructor (one-time, 90% Ethereum / 10% BSC).

**Where value leaves.** Burns, only via `send()` (bridge-out `_debit → _burn`) — the caller burns
their **own** balance and a LayerZero message credits the same shared-decimal amount on the far side.
There is **no public `burn`** (OZ `ERC20Burnable` is not inherited; the only `burn` in the tree is
LayerZero's `IMessagingChannel.burn` nonce interface, not a token burn — verified).

**Who holds power** (full detail in `live-state/authorities.json`):
- `owner` = **2-of-3 Gnosis Safe** `0xd18d…aaa5`: `setMinter`, `syncSupplyAllChains`, `setPeer`,
  `setDelegate`, all LayerZero config, ownership transfer. Also the LayerZero delegate.
- `multisig` = **4-of-6 Safe** `0xFA99…82Fb`, set once in the constructor and **immutable
  thereafter (no setter)**: `setWhitelisted`, `setTransferAllowedTime`.
- `isMinter[]` holders: currently **none** (every identified principal returns false); the owner can
  re-grant at will.

**Invariants honest users rely on** (the audit targets — a bug is a reachable state that breaks one):
- **(P1) No unprivileged mint / balance inflation.** Only minters, the endpoint-gated receive path,
  or the constructor can create tokens.
- **(P2) Cross-chain conservation.** A bridge cannot increase your total holdings across chains;
  every dest-mint is backed by an equal src-burn.
- **(P3) No unprivileged access to other users' balances.** Only ERC-20 allowance/ownership rules
  move someone else's tokens.
- **(P4) Privileged guards are not unprivileged-reachable.** No self-grant, no guard bypass.

All four hold under unprivileged attack (Artifacts 1–2). P1/P2 are additionally subject to the
off-chain DVN assumption (boundary §B).

---

## 2. Trust boundaries (in scope to *state*, excluded from *findings*)

### B-A. Owner is a fully-trusted mint authority (centralization, not an unprivileged exploit)
`syncSupplyAllChains(uint256)` (onlyOwner) sets the supply-cap counter to any value ≤ `MAX_SUPPLY`,
decoupled from real balances; combined with `setMinter(self)` + `mint()` the owner can mint up to the
cap and re-open it repeatedly. **This is the owner using owner powers** — the audit rules exclude "a
privileged party misusing their own legitimate powers," and an owner who can `setMinter` already has
unbounded mint, so the cap-reset grants no *new* capability. It is a genuine **centralization risk**,
not an unprivileged or unauthorized-access finding, and is reported as such. The powerholder is a
2-of-3 Safe with three signers shared across the BSC and Ethereum owner Safes (`live-state/`), so the
practical trust reduces to **2 of those 3 keys** (one is an EIP-7702 MetaMask smart account).
*Empirically confirmed reachable from the owner Safe but not from an unprivileged address —
`live-state/simulations.json`.*

### B-B. Cross-chain mint integrity depends on off-chain DVN attestation (unverifiable on-chain)
`lzReceive` mints on BSC. On-chain it is correctly gated: `msg.sender == endpoint` **and**
`origin.sender == peers[srcEid]` (the Ethereum twin), and the canonical EndpointV2 handles nonce
ordering / replay / payload-hash clearing (so the same message cannot be replayed into a second
mint). **But whether a message is delivered at all** is decided by the receive library's DVN check:
the two **required** DVNs (`0xD56e…c7cc` VerifierNetwork, `0xfD68…15f0` DVN), each attesting with a
**2-of-3 off-chain signer quorum**, must both sign. If **both** DVN operator sets were compromised or
colluded, they could attest a message with no matching Ethereum-side burn, minting **unbacked** PIEVERSE
on BSC and breaking P2 — with no on-chain defense, because the token trusts any message the endpoint
delivers. This is the standard LayerZero security assumption; it is **off-chain and I cannot verify it
from the chain.** What the chain *does* establish: quorum=2, signerSize=3 on each DVN, both DVNs
required, 0 optional (`live-state/layerzero.json`). What it does **not** establish: the DVN signer
addresses, whether the two DVN operator sets are independent (a shared operator would collapse "2
independent DVNs" into one point of failure), or who holds each DVN's `DEFAULT_ADMIN_ROLE` — the
`getLogs` history needed for this is behind a paid tier (`UNRESOLVED.md §2`).

### B-C. Safe signer key custody & LayerZero infra governance
The 2-of-3 / 4-of-6 thresholds are only meaningful if the keys are independently held (off-chain).
LayerZero can upgrade the executor impl and, via lib/DVN admins, alter the security stack
(`UNRESOLVED.md §3`). Both are named boundaries, not audited here.

---

## 3. Config coherence (audited as deployed, not in the abstract)

| Live value | Coherent? | Consequence |
|---|---|---|
| `transferAllowedTime = 1763118000` (2025-11-14, **past**), `ETA = 0` | yes | Restricted-period branch of `_update` is inert → transfers open. **Safe direction.** And `setTransferAllowedTime` can no longer re-arm it — see below. |
| `supplyAllChains` = 990.2M (BSC) / 999.4M (ETH) vs real supply 90.7M / 909.3M | counter ≫ local balance | Only *tightens* the `mint()` cap (headroom = MAX − counter ≈ 10M / 0.6M). Cannot underflow: max burnable = local totalSupply < counter on both chains. No unprivileged path. |
| `isMinter` = ∅, `isWhitelisted` = (a few), `peers` = {Ethereum only} | yes | No standing minter; only the Ethereum twin can trigger cross-chain mint. **Safe direction.** |
| DVN: 2 required, 0 optional, quorum 2/3 each; sharedDecimals 6, convRate 1e12 | yes | Standard OFT; dust (<1e12) kept by sender, not lost. |

**A config-driven *positive* safety property, verified empirically:** because `transferAllowedTime`
is now in the past, `setTransferAllowedTime(future)` — even from the multisig — **reverts** ("New
timestamp exceeds grace period"; the `else` branch computes `ETA = pastTime + 1 day`, still past, and
`require(newTimestamp <= ETA)` fails for any future timestamp). The multisig therefore **cannot
re-freeze transfers.** Confirmed by simulating the call from the real multisig Safe. No incoherent
parameter opens a path the code would otherwise close.

---

## ARTIFACT 1 — Complete externally-reachable entry-point enumeration

Deployed `PieverseOFT` exposes **55 ABI functions, no `receive`/`fallback`** (verified from ABI and
by reading every inherited base: `PieverseOFT`, `OFT`, `OFTCore`, `OAppSender`, `OAppReceiver`,
`OAppCore`, `OAppOptionsType3`, `OAppPreCrimeSimulator`, `ERC20`, `Ownable`). All inherited files are
byte-identical to upstream (`INTEGRITY.md`), so guard logic is the audited upstream logic.

### 1a. State-changing functions (19) — the ones that can move value or power

| # | Function | Guard | Can an arbitrary caller abuse it? |
|--:|---|---|---|
| 1 | `mint(address,uint256)` | `require(isMinter[msg.sender])` + cap `amount ≤ MAX_SUPPLY − supplyAllChains` | **No.** Attacker is not a minter → reverts "Not authorized to mint" (simulated). Mint is privileged (B-A). |
| 2 | `syncSupplyAllChains(uint256)` | `onlyOwner`, `≤ MAX_SUPPLY` | **No.** Reverts `OwnableUnauthorizedAccount` for non-owner (simulated). Privileged (B-A). |
| 3 | `setMinter(address)` | `onlyOwner` (toggles) | **No.** onlyOwner; no self-grant path (only owner can call). Simulated revert for non-owner. |
| 4 | `setWhitelisted(address)` | `require(msg.sender == multisig)` | **No.** multisig-only; only affects the (inert) restricted-period transfer gate. |
| 5 | `setTransferAllowedTime(uint256)` | `require(msg.sender == multisig)` | **No.** multisig-only; **additionally reverts for everyone now** (grace-period math, §3). |
| 6 | `setPeer(uint32,bytes32)` | `onlyOwner` | **No.** Setting a peer = authorizing a cross-chain mint source; onlyOwner. Simulated revert. |
| 7 | `setDelegate(address)` | `onlyOwner` | **No.** Configures LZ delegate on the endpoint; onlyOwner. |
| 8 | `setEnforcedOptions(EnforcedOptionParam[])` | `onlyOwner` | **No.** Affects gas/exec options only, not value; onlyOwner. |
| 9 | `setMsgInspector(address)` | `onlyOwner` | **No.** Optional msg inspector (unset); onlyOwner. |
| 10 | `setPreCrime(address)` | `onlyOwner` | **No.** preCrime hook (unset); onlyOwner. |
| 11 | `transferOwnership(address)` | `onlyOwner` | **No.** Standard OZ; simulated revert for non-owner. |
| 12 | `renounceOwnership()` | `onlyOwner` | **No.** Standard OZ. |
| 13 | `send((...),(uint,uint),address)` `payable` | none (permissionless) | **No.** Burns **msg.sender's own** tokens (`_debit`), credits equal shared-decimal amount on dest. Conservation-preserving; `_payNative` requires exact `msg.value`. See Artifact 2 §S3. |
| 14 | `transfer(address,uint256)` | ERC-20 balance | **No.** Moves caller's own tokens; `to==0` reverts (no burn-via-transfer). |
| 15 | `transferFrom(address,address,uint256)` | ERC-20 allowance | **No.** Standard allowance; no custom logic. |
| 16 | `approve(address,uint256)` | none (sets own allowance) | **No.** Sets caller's own allowance; standard. |
| 17 | `lzReceive((...),bytes32,bytes,address,bytes)` `payable` | `msg.sender==endpoint` **and** `origin.sender==peers[srcEid]` | **No on-chain.** Only the endpoint, only from the configured peer. Mint integrity ⇒ off-chain DVN (B-B). |
| 18 | `lzReceiveAndRevert(InboundPacket[])` `payable` | preCrime simulation; **always reverts** with `SimulationResult` | **No.** Never commits state (whole call reverts); only forwards trusted-peer packets to the onlySelf simulate. |
| 19 | `lzReceiveSimulate((...),...)` `payable` | `require(msg.sender == address(this))` (`OnlySelf`) | **No.** Only callable internally by (18); cannot be invoked directly by any external address. |

### 1b. View / pure functions (36) — read-only, cannot move value or power

`ETA`, `MAX_SUPPLY`, `SEND`, `SEND_AND_CALL`, `allowInitializePath`, `allowance`, `approvalRequired`,
`areTransfersAllowed`, `balanceOf`, `combineOptions`, `decimalConversionRate`, `decimals`,
`endpoint`, `enforcedOptions`, `isComposeMsgSender`, `isMinter`, `isPeer`, `isWhitelisted`,
`msgInspector`, `multisig`, `name`, `nextNonce`, `oApp`, `oAppVersion`, `oftVersion`, `owner`,
`peers`, `preCrime`, `quoteOFT`, `quoteSend`, `sharedDecimals`, `supplyAllChains`, `symbol`, `token`,
`totalSupply`, `transferAllowedTime`.

None writes state. `quoteOFT`/`quoteSend` return fee/amount previews consumed by the LZ send flow;
they read `_debitView` (pure dust math) and the endpoint quote — no manipulable internal accumulator,
and this token is not used as a price oracle by its own logic. `nextNonce`=0 (unordered) is
compensated by the endpoint's own replay protection (B-B). No view is load-bearing for an exploit.

---

## ARTIFACT 2 — State-dependency map & compositions examined

### 2a. Writers → readers for every mutable state variable

| State | Written by | Read by (trusts it) | Attacker can move the writer? |
|---|---|---|---|
| `supplyAllChains` | `mint` (+= , priv), `syncSupplyAllChains` (=, priv), **`_update` on burn (−=, unpriv via `send`)** | `mint` cap check (priv) | Yes, downward, via bridging out own tokens — **but the only reader is the privileged `mint`**, and lowering the counter only *loosens* a cap the attacker can't use. |
| `transferAllowedTime`, `ETA` | constructor; `setTransferAllowedTime` (multisig, now reverts) | `_update` restricted branch, `areTransfersAllowed` | No (multisig; and bricked). Value is past ⇒ branch inert. |
| `isMinter[]` | `setMinter` (owner) | `mint`, `_update` restricted mint branch | No (owner). |
| `isWhitelisted[]` | `setWhitelisted` (multisig) | `_update` restricted transfer branch (inert) | No (multisig). |
| `peers[]` | `setPeer` (owner) | `lzReceive` peer check, `send`/`_quote`, `allowInitializePath`, `isPeer` | No (owner). Controls the cross-chain mint source. |
| `multisig` | constructor only (**immutable**) | `setWhitelisted`, `setTransferAllowedTime` | No writer exists. |
| `enforcedOptions`,`msgInspector`,`preCrime` | owner setters | send options / (unset hooks) | No (owner); not value-bearing. |
| ERC-20 `_balances`/`_allowances`/`_totalSupply` | transfer/mint/burn/approve | transfer/send/mint | Only own balance/allowance (standard OZ v5.4.0, integrity-verified). |
| `owner`, `endpoint`(immutable), LZ `delegate`(in endpoint) | ownership fns / construction | all guards | No (owner/immutable). |

**The decisive observation:** every state an unprivileged actor *can* influence
(`supplyAllChains` via burns; their own ERC-20 balances) is read only by **privileged** functions or
by conservation-preserving transfers. No unprivileged writer feeds an unprivileged value-extractor.
That is why no two-function composition opens.

### 2b. Compositions, sequences, repetition & boundaries actually worked

| Composition examined | Result |
|---|---|
| **Bridge round-trip** BSC→ETH→BSC (`send`→`_credit` / `send`→`_credit`) | Conservation holds: burn X ⇒ mint X each hop; attacker ends with X (minus LZ fees). `supplyAllChains` on each chain drifts **down**, never up on receive (`_credit`'s `_mint` bypasses the counter) — a real accounting asymmetry, but it only *raises* the privileged mint cap headroom. **No unprivileged gain.** |
| **Split `send` into N calls** (repetition / rounding) | `_debitView` removes dust `<1e12` and the sender **keeps** the dust; no fee. Splitting yields ≤ one big call (more dust retained), never more. **Splitting is never profitable.** |
| **Drive `supplyAllChains` to underflow** to DoS bridging/burns | Needs a single burn > counter. Max burnable = local `totalSupply` (90.7M BSC / 909M ETH) < counter (990M / 999M). **Unreachable** at current config. |
| **Re-arm the transfer freeze** (multisig) then trap holders | `setTransferAllowedTime(future)` reverts for all callers now (§3, simulated). **Closed.** |
| **`_update` reentrancy** (side-effect after `super._update`) | OZ v5.4.0 `_update` has no external call (no ERC-777 hook); `mint`/`_credit`/`send` make no callback into a half-updated balance. **No reentrancy.** |
| **`_credit` mint to attacker-chosen address / arbitrary amount** | `to` and `amount` come from an endpoint-authenticated, peer-originated, replay-protected message; not attacker-injectable on-chain. Integrity ⇒ off-chain DVN (B-B). |
| **`transfer`/`_burn` to `address(0)`** to desync `supplyAllChains` | `transfer`/`_transfer` to 0 reverts (`ERC20InvalidReceiver`) before `_update`; the `to==0` branch is reached only by `_debit`'s legitimate `_burn`. **No stray decrement.** |
| **Trap/extract native (BNB)** via payable `send`/`lzReceive` | `_payNative` requires `msg.value == nativeFee` exactly (no excess retained); no `receive`/`fallback`; no withdraw/sweep. Nothing accumulates and nothing is extractable. |
| **Self-grant a privilege** (setMinter/owner) | `setMinter` is `onlyOwner`; no function lets a non-owner set `isMinter`, `owner`, or `multisig`. **No self-grant.** |

---

## 4. What I could not verify, and how the verdict would change

- **DVN off-chain honesty (B-B).** If both required DVN operator sets collude/are compromised, P2
  breaks (unbacked BSC mint) with no on-chain defense. The on-chain verdict ("no unprivileged bug")
  is **conditional on the LayerZero DVN trust assumption holding.** I could not enumerate the DVN
  signer addresses or confirm the two DVN sets are independent (paid-tier `getLogs`; `UNRESOLVED.md`).
- **Safe key independence (B-C).** The 2-of-3 owner authority is only as strong as three
  independently-held keys; not determinable on-chain.
- **Other-contract internals.** The 16 surrounding contracts (Gnosis Safe v1.4.1, LayerZero
  EndpointV2 / ULN libraries / DVNs / Executor) are canonical, verified, integrity-anchored code and
  were audited only at the boundary (their *role* and *authority*), not re-audited function-by-function;
  a latent bug in canonical LayerZero/Safe code is out of scope and assumed absent.

**Net:** on-chain, honest users are not robbed by an unprivileged actor. The residual risk is
**trust in the owner Safe** (can mint at will) and **trust in LayerZero's DVN layer** (backs
cross-chain conservation) — both stated here so the clean on-chain result is not mistaken for
trustlessness.
