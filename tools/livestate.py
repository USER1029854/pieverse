import chainlib as C, json
from eth_utils import keccak, to_checksum_address
from eth_abi import decode as abi_decode

T = "0x0e63b9c287e32a05e6b9ab8ee8df88a2760225a9"
out = {"target": to_checksum_address(T)}

# ---- core token state ----
core = {}
core["name"] = C.read_string(T, "name()")
core["symbol"] = C.read_string(T, "symbol()")
core["decimals"] = C.read_uint(T, "decimals()")
core["totalSupply"] = C.read_uint(T, "totalSupply()")
core["MAX_SUPPLY"] = C.read_uint(T, "MAX_SUPPLY()")
core["supplyAllChains"] = C.read_uint(T, "supplyAllChains()")
core["transferAllowedTime"] = C.read_uint(T, "transferAllowedTime()")
core["ETA"] = C.read_uint(T, "ETA()")
core["areTransfersAllowed"] = C.read_bool(T, "areTransfersAllowed()")
core["owner"] = C.read_address(T, "owner()")
core["multisig"] = C.read_address(T, "multisig()")
core["endpoint"] = C.read_address(T, "endpoint()")
core["token"] = C.read_address(T, "token()")
core["approvalRequired"] = C.read_bool(T, "approvalRequired()")
# oftVersion returns (bytes4, uint64)
r = C.call_typed(T, "oftVersion()", [], [], ["bytes4","uint64"])
core["oftVersion"] = [r[0].hex(), r[1]] if r else None
core["decimalConversionRate"] = C.read_uint(T, "decimalConversionRate()")
core["sharedDecimals"] = C.read_uint(T, "sharedDecimals()")
out["core"] = core

deployer = None
# ---- creation ----
cr = C.get_creation(T)
out["creation_raw"] = cr
if isinstance(cr, list) and cr:
    deployer = to_checksum_address(cr[0].get("contractCreator"))
    out["deployer"] = deployer
    out["creation_tx"] = cr[0].get("txHash")

# ---- isMinter checks on key addresses ----
addrs = {
    "owner": core["owner"], "multisig": core["multisig"],
    "endpoint": core["endpoint"], "deployer": deployer,
    "zero": C.ZERO, "self": to_checksum_address(T),
}
minter = {}
whitelisted = {}
for label, a in addrs.items():
    if not a: continue
    r = C.call_typed(T, "isMinter(address)", ["address"], [a], ["bool"])
    minter[f"{label}:{a}"] = r[0] if r else None
    r2 = C.call_typed(T, "isWhitelisted(address)", ["address"], [a], ["bool"])
    whitelisted[f"{label}:{a}"] = r2[0] if r2 else None
out["isMinter"] = minter
out["isWhitelisted"] = whitelisted

# ---- endpoint live state ----
ep = core["endpoint"]
if ep:
    epinfo = {"address": ep}
    epinfo["eid"] = C.read_uint(ep, "eid()")
    epinfo["delegate_of_target"] = C.read_address(ep, "delegates(address)") if False else None
    r = C.call_typed(ep, "delegates(address)", ["address"], [T], ["address"])
    epinfo["delegate_of_target"] = to_checksum_address(r[0]) if r else None
    # is endpoint itself a contract, verified?
    out["endpoint_info"] = epinfo

# ---- PeerSet logs to enumerate peers ----
peerset_topic = "0x" + keccak(text="PeerSet(uint32,bytes32)").hex()
j = C.es("logs", "getLogs", address=T, topic0=peerset_topic, fromBlock=0, toBlock="latest")
peers_events = []
if j.get("status") == "1" and isinstance(j.get("result"), list):
    for log in j["result"]:
        data = log["data"]
        # non-indexed: eid (uint32) and peer (bytes32) both in data
        b = bytes.fromhex(data[2:])
        eid = int.from_bytes(b[0:32], "big")
        peer = b[32:64]
        peers_events.append({"eid": eid, "peer": "0x"+peer.hex(),
                             "peer_addr": to_checksum_address("0x"+peer[-20:].hex()) if int.from_bytes(peer,'big')!=0 else None,
                             "block": int(log["blockNumber"],16), "tx": log["transactionHash"]})
out["peerset_events"] = peers_events

# current peer values for each seen eid
cur_peers = {}
for eid in sorted(set(e["eid"] for e in peers_events)):
    r = C.call_typed(T, "peers(uint32)", ["uint32"], [eid], ["bytes32"])
    if r:
        pv = r[0]
        cur_peers[eid] = {"raw":"0x"+pv.hex(), "addr": to_checksum_address("0x"+pv[-20:].hex()) if int.from_bytes(pv,'big')!=0 else None}
out["current_peers"] = cur_peers

print(json.dumps(out, indent=2, default=str))
