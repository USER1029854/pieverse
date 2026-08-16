# Integrity checks — is the surrounding code what it claims?

A diff-based review is blind if the "standard" bases were quietly altered. This checks the target's
inherited library code against **real upstream** (GitHub raw), not against a copy shipped with the
project, and anchors the deployed infrastructure to its canonical addresses. Reproducible via
[`tools/integrity_check.py`](tools/integrity_check.py); structured results in
[`integrity/report.json`](integrity/report.json).

Method: compare each bundled `.sol` in the target's verified source tree to the same path upstream,
after normalizing only line endings (CRLF→LF) and trailing whitespace. A single changed token in any
of these would show as `DIFFERENT`.

## Result: clean — 39 / 39 library files byte-identical to upstream

| Library set | Files | Mismatches | Upstream compared against |
|---|---:|---:|---|
| OpenZeppelin Contracts **v5.4.0** | 11 | **0** | `OpenZeppelin/openzeppelin-contracts@v5.4.0` |
| LayerZero **devtools** (oapp-evm + oft-evm) | 18 | **0** | `LayerZero-Labs/devtools@main` |
| LayerZero-**v2** protocol (interfaces, AddressCast, PacketV1Codec) | 10 | **0** | `LayerZero-Labs/LayerZero-v2@main` |

The security-critical inherited files — `ERC20.sol`, `Ownable.sol`, `SafeERC20.sol`, `OFT.sol`,
`OFTCore.sol`, `OAppCore.sol`, `OAppReceiver.sol`, `OAppSender.sol` and the message codecs — are all
in the identical set. **The only non-upstream Solidity in the target's source tree is
`src/PieverseOFT.sol`** (the ~200-line bespoke layer). An auditor can trust the bases and focus
entirely on that one file plus the authority/live-state findings.

> OZ version was pinned from the per-file header (`last updated v5.4.0`) and confirmed by hash;
> earlier candidate versions (v5.0.x–v5.3.0) did **not** match, so the "v5.4.0" claim is verified, not
> assumed. The one code-level difference that flagged during pinning
> (`currentAllowance < type(uint256).max` vs `!= type(uint256).max`) is a genuine upstream change
> that **landed in OZ v5.4.0** — it matches v5.4.0 exactly, so it is upstream evolution, not a
> project modification.

## Deployed-infrastructure canonicality

Shared infra is anchored to its well-known canonical address (deterministic deployments; verified
contract name/version on-chain). All match:

| Address | Expected | Basis |
|---|---|---|
| `0x29fcB43b46531BcA003ddC8FCB67FFE91900C762` | Gnosis **SafeL2 v1.4.1** singleton | deterministic Safe address; on-chain `VERSION()=1.4.1`, name `SafeL2` |
| `0x41675C099F32341bf84BFc5382aF534df5C7461a` | Gnosis **Safe v1.4.1 (non-L2)** singleton | deterministic Safe address; ETH owner-Safe logic |
| `0xfd0732Dc9E303f09fCEf3a7388Ad10A83459Ec99` | Safe v1.4.1 **CompatibilityFallbackHandler** | deterministic Safe address; handler on both BSC Safes |
| `0x1a44076050125825900e736c501f859c50fE728c` | LayerZero **EndpointV2** (all EVM chains) | verified `EndpointV2`; `eid()=30102` |
| `0x9F8C645f2D0b2159767Bd6E0839DE4BE49e823DE` | LayerZero **SendUln302** (BSC) | equals `endpoint.defaultSendLibrary(30101)` |
| `0xB217266c3A98C8B2709Ee26836C98cf12f6cCEC1` | LayerZero **ReceiveUln302** (BSC) | equals `endpoint.defaultReceiveLibrary(30101)` |

## Cross-deployment integrity (BSC target vs Ethereum twin)

The two same-address deployments were diffed directly: **source trees are byte-identical** (all 40
files). The deployed runtime **codehashes differ** (`0x3db2…cee2` BSC vs `0xa4ca…4657` ETH) — this is
the trailing Solidity **metadata (CBOR) hash**, expected to differ between separate compilations of
identical source; it is **not** a logic difference. The two twins run the same code.

## What integrity does *not* cover

- The **bytecode** of the LayerZero DVN/executor/library and Safe singletons was not byte-compared to
  a second source of truth beyond canonical-address anchoring + Etherscan verification (they are
  verified, canonical-address deployments; a byte-for-byte re-derivation would need the exact upstream
  build).
- Whether the DVN operator sets behave honestly is **off-chain** (see UNRESOLVED §2).
