import chainlib as C, json, os
from eth_utils import to_checksum_address
REPO="/home/user/pieverse"
LS=os.path.join(REPO,"live-state"); os.makedirs(LS,exist_ok=True)

def load(f):
    try: return json.load(open(f))
    except Exception: return {}

live = load("livestate_out.json")
lzc  = load("lz_config.json")
lzi  = load("lz_infra_live.json")
eth  = load("eth_side.json")
bsca = load("bsc_authorities.json")
sims = load("simulations.json")

def tok(x):
    return None if x is None else round(int(x)/10**18, 4)

block = int(C.rpc("eth_blockNumber", []), 16)
ts = int(C.rpc("eth_getBlockByNumber", [hex(block), False])["timestamp"], 16)
asof = {"bsc_block": block, "bsc_block_timestamp": ts, "captured_utc": "2026-08-16"}

# ---------- token_state.json ----------
core = live.get("core", {})
token_state = {
  "_as_of": asof,
  "target_bsc": {
    "address": "0x0E63B9C287E32A05E6b9AB8ee8dF88A2760225A9",
    "name": core.get("name"), "symbol": core.get("symbol"), "decimals": core.get("decimals"),
    "totalSupply_BSC": tok(core.get("totalSupply")),
    "MAX_SUPPLY": tok(core.get("MAX_SUPPLY")),
    "supplyAllChains_counter": tok(core.get("supplyAllChains")),
    "supplyAllChains_pct_of_cap": round(100*int(core.get("supplyAllChains"))/int(core.get("MAX_SUPPLY")),2),
    "remaining_mintable_under_current_counter": tok(int(core.get("MAX_SUPPLY"))-int(core.get("supplyAllChains"))),
    "transferAllowedTime": core.get("transferAllowedTime"),
    "transferAllowedTime_utc": "2025-11-14T11:00:00Z (past -> transfers OPEN)",
    "ETA_graceperiod": core.get("ETA"),
    "areTransfersAllowed": core.get("areTransfersAllowed"),
    "sharedDecimals": core.get("sharedDecimals"),
    "decimalConversionRate": core.get("decimalConversionRate"),
    "deploy_block": bsca.get("bsc_deploy_block"),
    "deploy_ts_utc": "2025-10-28T12:04:15Z",
    "runtime_codehash": bsca.get("bsc_codehash"),
  },
  "twin_ethereum": {
    "address": "0x0E63B9C287E32A05E6b9AB8ee8dF88A2760225A9",
    "totalSupply_ETH": tok(eth.get("core",{}).get("totalSupply")),
    "supplyAllChains_counter": tok(eth.get("core",{}).get("supplyAllChains")),
    "owner": eth.get("core",{}).get("owner"),
    "multisig": eth.get("core",{}).get("multisig"),
    "deployer": eth.get("eth_deployer"),
    "runtime_codehash": eth.get("eth_codehash"),
    "source_identical_to_bsc_target": True,
    "note": "Same address on Ethereum mainnet; the ONLY configured LayerZero peer (eid 30101). Source tree byte-identical to BSC target; runtime codehash differs only in trailing compiler-metadata (CBOR) bytes."
  },
  "cross_chain_conservation_snapshot": {
    "bsc_totalSupply": tok(core.get("totalSupply")),
    "eth_totalSupply": tok(eth.get("core",{}).get("totalSupply")),
    "sum_two_chains": tok(int(core.get("totalSupply"))+int(eth.get("core",{}).get("totalSupply"))),
    "MAX_SUPPLY": tok(core.get("MAX_SUPPLY")),
    "note": "Real circulating (BSC+ETH) ~1.0B ~= cap. But supplyAllChains counters are set independently per chain (BSC 990.2M, ETH 999.4M) and are decoupled from real balances; owner can reset either via syncSupplyAllChains."
  }
}
json.dump(token_state, open(os.path.join(LS,"token_state.json"),"w"), indent=2)

# ---------- authorities.json ----------
authorities = {
  "_as_of": asof,
  "bsc_target_roles": {
    "owner": {"address":"0xd18d0d81b640ec77dAda51eA2178659e835caaa5","type":"Gnosis SafeL2 v1.4.1","threshold":"2 of 3",
      "powers":["setMinter (grant/revoke mint to any address)","syncSupplyAllChains (reset cross-chain cap counter 0..MAX)","setPeer (set trusted cross-chain peer)","setDelegate (LayerZero config delegate)","setEnforcedOptions / LZ config","transferOwnership/renounceOwnership","setMsgInspector, setPreCrime"],
      "owners":["0x7a37945bF6c4a3A9454c4c808080Ba6063304590","0x07720CF13045b1DeF2Ab68f5CC2f8534bf433F61","0x48b87B0da8d15b28169728C9B888aE2641C2f1e9"],
      "modules":[], "guard":None, "fallback_handler":"0xfd0732Dc9E303f09fCEf3a7388Ad10A83459Ec99"},
    "multisig": {"address":"0xFA990268D84EC8C4ee792B15E607C872168482Fb","type":"Gnosis SafeL2 v1.4.1","threshold":"4 of 6",
      "powers":["setWhitelisted (whitelist for restricted-period transfers)","setTransferAllowedTime (transfer timelock, bounded by grace period)"],
      "owners":["0x7a37945bF6c4a3A9454c4c808080Ba6063304590","0x9C99003D77715A0d96419fD683546f6c2Ce6215f","0x677082d633D65B12f69384a28B6F793d3baE4a1C","0x5F1B567E94f12D16A7997d9bd548b636A07C02d1","0x07720CF13045b1DeF2Ab68f5CC2f8534bf433F61","0x48b87B0da8d15b28169728C9B888aE2641C2f1e9"],
      "modules":[], "guard":None, "fallback_handler":"0xfd0732Dc9E303f09fCEf3a7388Ad10A83459Ec99"},
    "layerzero_delegate": {"address":"0xd18d0d81b640ec77dAda51eA2178659e835caaa5","note":"= owner Safe. Can set the OApp's LayerZero security config (libraries, DVNs, executor) directly on the endpoint."},
    "minters_current": {"status":"NO standing minter among all identified principals",
      "checked_false":["owner Safe 0xd18d","multisig Safe 0xFA99","deployer 0x7a37","ETH owner 0x1B24","signer 0x0772","signer 0x48b8"],
      "note":"Constructor grants isMinter[deployer/initial-owner]=true; that grant has since been toggled off (mirrors the ETH side). The owner Safe can re-grant mint to ANY address at will (proven by simulation). Exhaustive enumeration of every address ever granted isMinter requires MinterUpdated logs (see UNRESOLVED)."}
  },
  "safe_signers": {
    "0x7a37945bF6c4a3A9454c4c808080Ba6063304590":{"role":"signer on BOTH BSC safes + ETH owner safe; DEPLOYER of both twins; ETH twin 'multisig'","type":"EOA"},
    "0x07720CF13045b1DeF2Ab68f5CC2f8534bf433F61":{"role":"signer on BSC owner+multisig safes AND ETH owner safe","type":"EIP-7702 delegated EOA -> 0x63c0c19a282a1B52b07dD5a65b58948A07DAE32B (MetaMask EIP7702StatelessDeleGator)"},
    "0x48b87B0da8d15b28169728C9B888aE2641C2f1e9":{"role":"signer on BSC owner+multisig safes AND ETH owner safe","type":"EOA"},
    "0x9C99003D77715A0d96419fD683546f6c2Ce6215f":{"role":"signer on BSC multisig safe","type":"EOA"},
    "0x677082d633D65B12f69384a28B6F793d3baE4a1C":{"role":"signer on BSC multisig safe","type":"EOA"},
    "0x5F1B567E94f12D16A7997d9bd548b636A07C02d1":{"role":"signer on BSC multisig safe","type":"EOA (0 BNB balance)"}
  },
  "ethereum_twin_roles": {
    "owner":{"address":"0x1B24eea1585375ab78efA5baAF4111B83bdCae2c","type":"Gnosis Safe v1.4.1 (non-L2)","threshold":"2 of 3",
      "owners":["0x7a37945bF6c4a3A9454c4c808080Ba6063304590","0x48b87B0da8d15b28169728C9B888aE2641C2f1e9","0x07720CF13045b1DeF2Ab68f5CC2f8534bf433F61"],
      "note":"SAME 3 signers as the BSC owner Safe. Controls the ETH twin: can mint on ETH and bridge to BSC (burn-ETH -> mint-BSC), and reset the ETH cap."},
    "multisig":{"address":"0x7a37945bF6c4a3A9454c4c808080Ba6063304590","type":"EOA (the deployer)","note":"On ETH the whitelist/timelock authority is a bare EOA, not a Safe (asymmetry vs BSC)."},
    "ownership_history":[{"block":23679919,"event":"deploy: owner = 0x7a37 (deployer)"},{"block":23789421,"event":"owner -> 0x1B24 Safe"}],
    "minter_history":[{"block":23847050,"event":"isMinter[0x7a37] set FALSE (revoked)"}]
  }
}
json.dump(authorities, open(os.path.join(LS,"authorities.json"),"w"), indent=2)

# ---------- layerzero.json ----------
layerzero = {
  "_as_of": asof,
  "endpoint":"0x1a44076050125825900e736c501f859c50fE728c (canonical LayerZero V2 EndpointV2)",
  "local_eid":30102, "configured_peers":{"30101 (Ethereum)":"0x0E63B9C287E32A05E6b9AB8ee8dF88A2760225A9 (the ETH twin)"},
  "libraries":{
    "send_library":lzc.get("send_library"), "send_is_default":lzc.get("send_is_default"),
    "receive_library":lzc.get("receive_library"), "receive_is_default":lzc.get("receive_is_default"),
    "note":"Explicitly pinned by owner but equal to endpoint defaults (SendUln302 / ReceiveUln302)."
  },
  "mint_delivery_path_ETH_to_BSC":{
    "receive_library":lzc.get("receive_library"),
    "required_DVNs":lzc.get("receive_uln_config",{}).get("requiredDVNs"),
    "requiredDVNCount":lzc.get("receive_uln_config",{}).get("requiredDVNCount"),
    "optionalDVNCount":lzc.get("receive_uln_config",{}).get("optionalDVNCount"),
    "confirmations":lzc.get("receive_uln_config",{}).get("confirmations"),
    "meaning":"For a message from the ETH peer to be committed and delivered (=> _credit => _mint on BSC), BOTH required DVNs must attest. No optional DVNs."
  },
  "send_path_BSC_to_ETH":{
    "send_library":lzc.get("send_library"),
    "required_DVNs":lzc.get("send_uln_config",{}).get("requiredDVNs"),
    "confirmations":lzc.get("send_uln_config",{}).get("confirmations"),
    "executor":lzc.get("executor_config",{}).get("executor"),
    "maxMessageSize":lzc.get("executor_config",{}).get("maxMessageSize")
  },
  "DVNs":{
    "0xD56e4eAb23cb81f43168F9F45211Eb027b9aC7cc":{"contract":"VerifierNetwork","quorum":2,"signerSize":3,"offchain":"2-of-3 off-chain signer set attests messages"},
    "0xfD6865c841c2d64565562fCc7e05e619A30615f0":{"contract":"DVN (LayerZero Labs)","quorum":2,"signerSize":3,"offchain":"2-of-3 off-chain signer set attests messages"}
  },
  "executor":{"proxy":lzi.get("executor",{}).get("proxy"),"impl":lzi.get("executor",{}).get("impl"),"proxy_admin":lzi.get("executor",{}).get("admin")},
  "infra_controllers":{
    "endpoint/sendlib/recvlib owner":"0xEFACCEc3B9661b5ff62418243c013f2F58Ce1350 (LayerZero)",
    "executor proxy admin":lzi.get("executor",{}).get("admin"),
    "DVN role admin":"AccessControl (DEFAULT_ADMIN_ROLE / setSigner / setQuorum) — LayerZero/DVN-operator controlled",
    "note":"All LayerZero infrastructure is canonical and LayerZero-controlled. Its upgrade/governance authorities are named here but treated as a shared-infrastructure boundary (not recursed into)."
  }
}
json.dump(layerzero, open(os.path.join(LS,"layerzero.json"),"w"), indent=2)

# copy simulations
json.dump(sims, open(os.path.join(LS,"simulations.json"),"w"), indent=2)

print("Wrote live-state/: token_state.json, authorities.json, layerzero.json, simulations.json")
print("as of BSC block", block, "ts", ts)
