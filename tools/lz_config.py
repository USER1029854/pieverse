import chainlib as C, json
from eth_utils import to_checksum_address

T = "0x0e63b9c287e32a05e6b9ab8ee8df88a2760225a9"
EP = "0x1a44076050125825900e736c501f859c50fE728c"
REMOTE = 30101  # Ethereum (the only peer)
out = {"endpoint": EP, "remote_eid": REMOTE, "local_eid": 30102}

# Send library for BSC->ETH
r = C.call_typed(EP, "getSendLibrary(address,uint32)", ["address","uint32"], [T, REMOTE], ["address"])
send_lib = to_checksum_address(r[0]) if r else None
out["send_library"] = send_lib
r = C.call_typed(EP, "isDefaultSendLibrary(address,uint32)", ["address","uint32"], [T, REMOTE], ["bool"])
out["send_is_default"] = r[0] if r else None

# Receive library for ETH->BSC (the MINT delivery path)
r = C.call_typed(EP, "getReceiveLibrary(address,uint32)", ["address","uint32"], [T, REMOTE], ["address","bool"])
if r:
    out["receive_library"] = to_checksum_address(r[0]); out["receive_is_default"] = r[1]
recv_lib = out.get("receive_library")

# default libs (for reference)
r = C.call_typed(EP, "defaultSendLibrary(uint32)", ["uint32"], [REMOTE], ["address"])
out["default_send_library"] = to_checksum_address(r[0]) if r else None
r = C.call_typed(EP, "defaultReceiveLibrary(uint32)", ["uint32"], [REMOTE], ["address"])
out["default_receive_library"] = to_checksum_address(r[0]) if r else None

ULN = "(uint64,uint8,uint8,uint8,address[],address[])"
def uln(lib, label):
    r = C.call_typed(lib, "getUlnConfig(address,uint32)", ["address","uint32"], [T, REMOTE], [ULN])
    if not r: return None
    c = r[0]
    return {"confirmations": c[0], "requiredDVNCount": c[1], "optionalDVNCount": c[2],
            "optionalDVNThreshold": c[3],
            "requiredDVNs": [to_checksum_address(x) for x in c[4]],
            "optionalDVNs": [to_checksum_address(x) for x in c[5]]}

if send_lib:
    out["send_uln_config"] = uln(send_lib, "send")
    r = C.call_typed(send_lib, "getExecutorConfig(address,uint32)", ["address","uint32"], [T, REMOTE], ["(uint32,address)"])
    if r:
        out["executor_config"] = {"maxMessageSize": r[0][0], "executor": to_checksum_address(r[0][1])}
if recv_lib:
    out["receive_uln_config"] = uln(recv_lib, "receive")

# Safe signer EOA check
signers = ["0x7a37945bF6c4a3A9454c4c808080Ba6063304590","0x07720CF13045b1DeF2Ab68f5CC2f8534bf433F61",
 "0x48b87B0da8d15b28169728C9B888aE2641C2f1e9","0x9C99003D77715A0d96419fD683546f6c2Ce6215f",
 "0x677082d633D65B12f69384a28B6F793d3baE4a1C","0x5F1B567E94f12D16A7997d9bd548b636A07C02d1"]
sig_info = {}
for s in signers:
    code = C.get_code(s)
    sig_info[to_checksum_address(s)] = {"is_contract": code not in (None,"0x"), "codelen": (len(code)-2)//2 if code and code!="0x" else 0, "bnb_balance_wei": C.get_balance(s)}
out["safe_signers"] = sig_info

print(json.dumps(out, indent=2, default=str))
json.dump(out, open("lz_config.json","w"), indent=2, default=str)
