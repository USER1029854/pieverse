"""
chainlib.py — helper library for the Pieverse contract-audit repo assembly.
Wraps Etherscan V2 (multichain) + BSC JSON-RPC + ABI encode/decode.
"""
import json, os, time, sys, urllib.request, urllib.parse, urllib.error
from eth_utils import keccak, to_checksum_address, to_hex
from eth_abi import encode as abi_encode, decode as abi_decode

ES_KEY = os.environ.get("ES_KEY", "R6PYYNEX4CNFAXX4YX3K8W4NXSBGGG4QGJ")
BLOCKSCOUT_KEY = os.environ.get("BLOCKSCOUT_KEY", "proapi_CXlzRYJyLN9T7Uxugw1KTDV51rjzCrMXVSKTfyf5Tn5CUzrqEWYCSWcXQUiKfmNB_fNH9s")
CHAINID = 56  # BSC
ES_V2 = "https://api.etherscan.io/v2/api"

RPCS = [
    "https://bsc-dataseed.bnbchain.org",
    "https://bsc.publicnode.com",
    "https://bsc-dataseed1.binance.org",
    "https://bsc-dataseed2.bnbchain.org",
]

ZERO = "0x0000000000000000000000000000000000000000"
DEAD = "0x000000000000000000000000000000000000dEaD"

_last_es_call = [0.0]

def _http_post(url, data, timeout=40):
    req = urllib.request.Request(url, data=json.dumps(data).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

def _http_get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "audit/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode()

# ---------------- Etherscan V2 ----------------
def es(module, action, chainid=CHAINID, **params):
    """Call Etherscan V2 API with rate limiting + retry."""
    p = {"chainid": chainid, "module": module, "action": action, "apikey": ES_KEY}
    p.update({k: v for k, v in params.items() if v is not None})
    url = ES_V2 + "?" + urllib.parse.urlencode(p)
    for attempt in range(5):
        # rate limit ~4/sec
        dt = time.time() - _last_es_call[0]
        if dt < 0.26:
            time.sleep(0.26 - dt)
        _last_es_call[0] = time.time()
        try:
            raw = _http_get(url)
            j = json.loads(raw)
            # Handle rate-limit message
            if isinstance(j.get("result"), str) and "rate limit" in j.get("result", "").lower():
                time.sleep(1.5 * (attempt + 1))
                continue
            return j
        except Exception as e:
            if attempt == 4:
                return {"status": "0", "message": str(e), "result": None}
            time.sleep(1.0 * (attempt + 1))
    return {"status": "0", "message": "exhausted", "result": None}

def get_source(address, chainid=CHAINID):
    j = es("contract", "getsourcecode", chainid=chainid, address=address)
    res = j.get("result")
    if isinstance(res, list) and res:
        return res[0]
    return None

def get_abi(address, chainid=CHAINID):
    j = es("contract", "getabi", chainid=chainid, address=address)
    if j.get("status") == "1":
        try:
            return json.loads(j["result"])
        except Exception:
            return None
    return None

def get_creation(addresses, chainid=CHAINID):
    """addresses: list or single. Returns list of {contractAddress, contractCreator, txHash}."""
    if isinstance(addresses, str):
        addresses = [addresses]
    j = es("contract", "getcontractcreation", chainid=chainid,
           contractaddresses=",".join(addresses))
    if j.get("status") == "1":
        return j["result"]
    return []

# ---------------- BSC RPC ----------------
_rpc_id = [0]
def rpc(method, params, timeout=40):
    _rpc_id[0] += 1
    payload = {"jsonrpc": "2.0", "method": method, "params": params, "id": _rpc_id[0]}
    last_err = None
    for endpoint in RPCS:
        for attempt in range(2):
            try:
                j = _http_post(endpoint, payload, timeout=timeout)
                if "error" in j:
                    last_err = j["error"]
                    # Some errors are node-specific; try next endpoint
                    break
                return j.get("result")
            except Exception as e:
                last_err = str(e)
                time.sleep(0.5)
    raise RuntimeError(f"RPC {method} failed: {last_err}")

def get_code(address):
    return rpc("eth_getCode", [address, "latest"])

def is_contract(address):
    c = get_code(address)
    return c is not None and c != "0x" and len(c) > 2

def get_storage(address, slot):
    if isinstance(slot, int):
        slot = hex(slot)
    return rpc("eth_getStorageAt", [address, slot, "latest"])

def get_balance(address):
    return int(rpc("eth_getBalance", [address, "latest"]), 16)

def eth_call(to, data, from_addr=None, block="latest"):
    call = {"to": to, "data": data}
    if from_addr:
        call["from"] = from_addr
    return rpc("eth_call", [call, block])

def selector(sig):
    return keccak(text=sig)[:4]

def encode_call(sig, argtypes, args):
    return "0x" + selector(sig).hex() + (abi_encode(argtypes, args).hex() if argtypes else "")

def call_typed(to, sig, argtypes, args, rettypes, from_addr=None):
    """Call a function and decode result. Returns decoded tuple or None on revert."""
    data = encode_call(sig, argtypes, args)
    try:
        res = eth_call(to, data, from_addr=from_addr)
    except Exception:
        return None
    if res is None or res == "0x":
        return None
    try:
        return abi_decode(rettypes, bytes.fromhex(res[2:]))
    except Exception:
        return None

# Convenience readers
def read_address(to, sig, from_addr=None):
    r = call_typed(to, sig, [], [], ["address"], from_addr)
    return to_checksum_address(r[0]) if r else None

def read_uint(to, sig, from_addr=None):
    r = call_typed(to, sig, [], [], ["uint256"], from_addr)
    return r[0] if r else None

def read_string(to, sig):
    r = call_typed(to, sig, [], [], ["string"])
    return r[0] if r else None

def read_bool(to, sig):
    r = call_typed(to, sig, [], [], ["bool"])
    return r[0] if r else None

# EIP-1967 slots
EIP1967_IMPL = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
EIP1967_ADMIN = "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"
EIP1967_BEACON = "0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50"
# OpenZeppelin transparent proxy legacy slot
OZ_IMPL_LEGACY = "0x7050c9e0f4ca769c69bd3a8ef740bc37934f8e2c036e5a723fd8ee048ed3f8c6"

def slot_to_address(val):
    if not val or val == "0x" or int(val, 16) == 0:
        return None
    return to_checksum_address("0x" + val[-40:])

def detect_proxy(address):
    """Return dict describing proxy type + implementation, or None."""
    out = {}
    impl = slot_to_address(get_storage(address, EIP1967_IMPL))
    if impl:
        out["type"] = "EIP1967"
        out["implementation"] = impl
        admin = slot_to_address(get_storage(address, EIP1967_ADMIN))
        if admin:
            out["admin"] = admin
        return out
    beacon = slot_to_address(get_storage(address, EIP1967_BEACON))
    if beacon:
        out["type"] = "EIP1967-beacon"
        out["beacon"] = beacon
        bi = read_address(beacon, "implementation()")
        if bi:
            out["implementation"] = bi
        return out
    legacy = slot_to_address(get_storage(address, OZ_IMPL_LEGACY))
    if legacy:
        out["type"] = "OZ-legacy"
        out["implementation"] = legacy
        return out
    # EIP-1167 minimal proxy: bytecode pattern
    code = get_code(address)
    if code and len(code) >= 90:
        c = code[2:]
        # 363d3d373d3d3d363d73 <20-byte addr> 5af43d82803e903d91602b57fd5bf3
        if c.startswith("363d3d373d3d3d363d73") and "5af43d82803e903d91602b57fd5bf3" in c:
            target = "0x" + c[20:60]
            out["type"] = "EIP1167-minimal"
            out["implementation"] = to_checksum_address(target)
            return out
    return None

if __name__ == "__main__":
    # smoke test
    print("block:", int(rpc("eth_blockNumber", []), 16))
    print("target is_contract:", is_contract(sys.argv[1] if len(sys.argv) > 1 else "0x0e63b9c287e32a05e6b9ab8ee8df88a2760225a9"))
