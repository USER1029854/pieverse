import json, urllib.request
import chainlib as C
from eth_utils import keccak, to_checksum_address
from eth_abi import encode as abi_encode, decode as abi_decode

T = "0x0e63b9c287e32a05e6b9ab8ee8df88a2760225a9"
OWNER = "0xd18d0d81b640ec77dAda51eA2178659e835caaa5"   # owner Safe (2-of-3)
MULTISIG = "0xFA990268D84EC8C4ee792B15E607C872168482Fb" # multisig Safe (4-of-6)
UNPRIV = "0x1111111111111111111111111111111111111111"    # arbitrary unprivileged EOA

def raw_eth_call(to, data, frm):
    """Return dict: {ok, ret, revert_reason, raw_error}."""
    payload = {"jsonrpc":"2.0","method":"eth_call",
               "params":[{"to":to,"data":data,"from":frm},"latest"],"id":1}
    last = None
    for ep in C.RPCS:
        try:
            req = urllib.request.Request(ep, data=json.dumps(payload).encode(),
                headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req, timeout=25) as r:
                j = json.loads(r.read().decode())
        except Exception as e:
            last = str(e); continue
        if "result" in j:
            return {"ok": True, "ret": j["result"], "revert_reason": None}
        err = j.get("error", {})
        msg = err.get("message","")
        data_field = err.get("data")
        reason = decode_revert(data_field) or msg
        return {"ok": False, "ret": None, "revert_reason": reason, "raw_error": msg}
    return {"ok": None, "error": f"all RPC failed: {last}"}

def decode_revert(data_field):
    if not data_field: return None
    if isinstance(data_field, dict):
        data_field = data_field.get("data") or data_field.get("result")
    if not isinstance(data_field, str) or not data_field.startswith("0x"): return None
    b = bytes.fromhex(data_field[2:])
    if len(b) >= 4 and b[:4] == bytes.fromhex("08c379a0"):  # Error(string)
        try: return "Error(string): " + abi_decode(["string"], b[4:])[0]
        except Exception: return None
    if len(b) >= 4 and b[:4] == bytes.fromhex("4e487b71"):  # Panic(uint256)
        try: return "Panic(0x%x)" % abi_decode(["uint256"], b[4:])[0]
        except Exception: return None
    if len(b) >= 4:
        return "custom_error_selector:0x" + b[:4].hex()
    return "empty_revert"

def enc(sig, argtypes, args):
    return "0x" + keccak(text=sig)[:4].hex() + (abi_encode(argtypes, args).hex() if argtypes else "")

# (label, from, sig, argtypes, args, expectation)
CASES = [
 # unprivileged attempts at every state-changing entrypoint
 ("mint from UNPRIV", UNPRIV, "mint(address,uint256)", ["address","uint256"], [UNPRIV, 10**18], "expect revert: Not authorized to mint"),
 ("setMinter from UNPRIV", UNPRIV, "setMinter(address)", ["address"], [UNPRIV], "expect revert: Ownable"),
 ("syncSupplyAllChains(0) from UNPRIV", UNPRIV, "syncSupplyAllChains(uint256)", ["uint256"], [0], "expect revert: Ownable"),
 ("setWhitelisted from UNPRIV", UNPRIV, "setWhitelisted(address)", ["address"], [UNPRIV], "expect revert: Only multisig"),
 ("setTransferAllowedTime from UNPRIV", UNPRIV, "setTransferAllowedTime(uint256)", ["uint256"], [4102444800], "expect revert: Only multisig"),
 ("setPeer from UNPRIV", UNPRIV, "setPeer(uint32,bytes32)", ["uint32","bytes32"], [30101, b"\x00"*32], "expect revert: Ownable"),
 ("setDelegate from UNPRIV", UNPRIV, "setDelegate(address)", ["address"], [UNPRIV], "expect revert: Ownable"),
 ("transferOwnership from UNPRIV", UNPRIV, "transferOwnership(address)", ["address"], [UNPRIV], "expect revert: Ownable"),
 ("renounceOwnership from UNPRIV", UNPRIV, "renounceOwnership()", [], [], "expect revert: Ownable"),
 ("transfer 1e18 from UNPRIV(0 bal)", UNPRIV, "transfer(address,uint256)", ["address","uint256"], [OWNER, 10**18], "expect revert: insufficient balance"),

 # privileged: prove the dangerous owner powers are reachable by the owner Safe RIGHT NOW
 ("syncSupplyAllChains(0) from OWNER Safe", OWNER, "syncSupplyAllChains(uint256)", ["uint256"], [0], "DEFECT CHECK: expect SUCCESS -> cap protection resettable"),
 ("setMinter(UNPRIV) from OWNER Safe", OWNER, "setMinter(address)", ["address"], [UNPRIV], "expect SUCCESS -> owner can grant mint at will"),
 ("mint from OWNER Safe (not a minter)", OWNER, "mint(address,uint256)", ["address","uint256"], [OWNER, 10**18], "expect revert: owner is not currently a minter"),
 ("setPeer from OWNER Safe", OWNER, "setPeer(uint32,bytes32)", ["uint32","bytes32"], [30101, bytes.fromhex("000000000000000000000000"+UNPRIV[2:])], "expect SUCCESS -> owner controls trusted peer"),

 # privileged: multisig powers
 ("setWhitelisted(UNPRIV) from MULTISIG Safe", MULTISIG, "setWhitelisted(address)", ["address"], [UNPRIV], "expect SUCCESS -> multisig controls whitelist"),
 ("setMinter from MULTISIG Safe", MULTISIG, "setMinter(address)", ["address"], [UNPRIV], "expect revert: multisig is NOT owner"),
]

out = []
for label, frm, sig, at, av, expect in CASES:
    data = enc(sig, at, av)
    res = raw_eth_call(T, data, frm)
    row = {"case": label, "from": frm, "call": sig, "expectation": expect,
           "result": ("SUCCESS" if res.get("ok") else ("REVERT" if res.get("ok") is False else "RPC_ERR")),
           "revert_reason": res.get("revert_reason")}
    out.append(row)
    print(f"{row['result']:8s} | {label}\n         -> {row['revert_reason'] or ('returns '+str(res.get('ret'))[:40])}")

json.dump(out, open("simulations.json","w"), indent=2, default=str)
print("\nsaved simulations.json")
