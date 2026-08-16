# Unresolved / bounded-gap register

Every address that could not be fully followed, every contract that resisted analysis, every
off-chain component in the trust path, and every authority that could not be pinned down — each with
what it might hide and the evidence that bounds it. Ordered by how much a wrong assumption here would
cost the audit.

The trust graph itself is **fully resolved on-chain**: all 17 reached contracts are
source-verified (nothing needed bytecode recovery or decompilation; no opaque value-holding blob
remains). The gaps below are therefore about **history, off-chain actors, and a deliberate
infra boundary** — not unread contract code.

---

## 1. BSC administrative event history — `MinterUpdated`, `WhitelistUpdated`, `OwnershipTransferred`, `PeerSet`, `DelegateSet`
**Status:** could not fetch over the contract's full life (deploy block 66,196,536 → head, ~50M blocks).

**Why:** Etherscan V2 **free tier blocks `logs`/`getcontractcreation`/`txlist` for BSC** ("Free API
access is not supported for this chain"); every reachable public BSC RPC either refuses `eth_getLogs`
(dataseed: quota "limit exceeded" even at 2k-block spans; publicnode: 403), caps ranges to ≤50 blocks
(1rpc, blxrbdn, 48.club), or hard rate-limits (zan/blast/onfinality: 429; drpc free: 400). See
`tools/` for the exact probes. An archive endpoint with wide `getLogs` (paid Alchemy/QuickNode/Ankr
key, or BscScan Pro) resolves this immediately.

**What it hides:** any address *ever* granted `isMinter` or `isWhitelisted` on BSC that is not in the
candidate set I probed directly; the BSC ownership-transfer history; the exact block at which the
current owner/multisig/delegate were set.

**Why it is bounded (and low-impact):**
- Current `isMinter == false` for **every** identified principal — owner Safe, multisig Safe,
  deployer `0x7a37`, all six Safe signers, ETH owner — confirmed by direct `eth_call`
  (`live-state/authorities.json`, `live-state/raw/bsc_authorities.json`).
- The **owner Safe can grant `isMinter` to any address at any time** (proven live in
  `live-state/simulations.json`), so the *effective* minting authority is the owner Safe regardless
  of the standing set. An undiscovered standing minter would be strictly weaker than the owner.
- The **Ethereum twin's** equivalent logs are free and were fully retrieved
  (`live-state/raw/eth_side.json`): they show exactly one minter change — `isMinter[deployer]` set
  **false** — i.e. the "grant-at-deploy-in-constructor, then revoke" pattern. BSC almost certainly
  mirrors this, and the direct probes are consistent with it.

**Evidence gathered in lieu:** direct `isMinter`/`isWhitelisted` probes on all candidates; full ETH
twin log history; the constructor grant is visible in source.

---

## 2. DVN off-chain signer sets (the cross-chain **mint-attestation** authority)
**Status:** partially resolved — quorum and size known, individual signer addresses not enumerated.

The two **required** DVNs on the ETH→BSC receive path each attest with a **2-of-3** off-chain
signature (`quorum()=2`, `signerSize()=3`, read live — `live-state/layerzero.json`). Their joint
attestation is what causes an ETH-side `send` to be delivered as a **mint** on BSC.

**What it hides:** the concrete signer addresses of each DVN, whether the two required DVN operator
sets are independent or overlap (a shared operator ⇒ correlated failure ⇒ the "2 independent DVNs"
assumption is weaker than it looks), and the DVNs' `DEFAULT_ADMIN_ROLE` holders (who can
`setSigner`/`setQuorum`). Enumerating these needs the same DVN event logs blocked in §1.

**Why it matters:** this is the off-chain trust that backs cross-chain mint conservation. The token
code assumes a message delivered by the endpoint is a legitimately-burned-elsewhere transfer; that
assumption is only as strong as "at least one of each DVN's 3 signers is honest AND the two DVN sets
don't collude." Named here so the audit does not silently assume it.

**Evidence gathered:** `quorum`/`signerSize`/contract identity (`VerifierNetwork`, `DVN`) on-chain;
both are canonical LayerZero DVN contracts (verified source saved).

---

## 3. LayerZero infrastructure governance (deliberate boundary)
**Status:** named, not recursed into.

The endpoint, both message libraries, the DVNs and the executor are canonical LayerZero contracts
controlled by LayerZero, not by Pieverse:
- endpoint / SendUln302 / ReceiveUln302 `owner` = `0xEFACCEc3B9661b5ff62418243c013f2F58Ce1350`
- executor proxy admin (can upgrade the executor impl) = `0xA3802E7599409e709eDcCF63FE5eA4A5A02A2d57`
- DVN admins = AccessControl `DEFAULT_ADMIN_ROLE` on each DVN

**What it hides:** LayerZero's own ability to change the security stack (upgrade the executor, or via
lib/DVN admin alter behavior). These addresses were **not** classified (EOA vs multisig) or followed
into LayerZero's governance, because that is shared cross-ecosystem infrastructure, not part of
Pieverse's bespoke graph. If the audit's scope includes "can LayerZero itself rug this token," these
three handles are the entry points to pull on.

**Evidence gathered:** the controlling addresses are recorded (`live-state/layerzero.json`); the
contracts themselves are verified and integrity-anchored to canonical addresses (INTEGRITY.md).

---

## 4. Off-chain: Safe signer key custody
**Status:** off-chain by nature.

The 2-of-3 owner authority (BSC and ETH) reduces to custody of three private keys:
`0x7a37…4590`, `0x0772…3F61`, `0x48b8…f1e9`. One (`0x0772`) is an **EIP-7702 MetaMask smart
account** (delegate code saved), so its "key" is itself a smart-account policy whose session/
permission state is off-chain. **What it hides:** the real-world separation and security of these
keys (are they 3 people, or one person with 3 keys?) — the 2-of-3 threshold is only meaningful if the
keys are independently held. Not determinable on-chain.

---

## 5. Off-chain: Executor operator behavior
**Status:** named; liveness-only role.

The LayerZero Executor's off-chain operator delivers messages by calling `lzReceive`. Given the DVN
gate, this is a **liveness** function (can withhold/delay delivery, cannot forge). Listed for
completeness; low safety impact.

---

## Not unresolved (recorded here to prevent re-investigation)
- **No unverified contracts** in the value path — all 17 nodes have verified source; nothing required
  decompilation or selector recovery.
- **No proxy left unresolved** — the two Safe proxies and the executor `TransparentUpgradeableProxy`
  are all resolved to their implementations, which are saved.
- **No hidden Safe modules/guards** — both BSC Safes and the ETH Safe report empty module lists and
  no guard (direct reads), so there is no non-owner execution path through the Safes.
- **Bases are not doctored** — see INTEGRITY.md (39/39 library files byte-identical to real upstream).
- **Deployer identity** — `0x7a37945bF6c4a3A9454c4c808080Ba6063304590` (from the free ETH creation
  record; the same EOA deployed both twins and is a signer on every Safe).
- **The PancakeSwap trading pool is intentionally out-of-graph** — it is a value venue, not a
  dependency or authority of the token (the token's code never references it; it holds no power over
  the token). "What can drain it" reduces to the mint authorities already mapped. See MAP.md §8 for
  the full reasoning; this is a stated scoping boundary, not an unresolved item.
