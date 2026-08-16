import chainlib as C, json
from eth_utils import to_checksum_address

GUARD_SLOT = "0x4a204f620c8c5ccdca3fd54d003badd85ba500436a431f0cbda4f558c93c34c8"
FBH_SLOT   = "0x6c9a6c4a39284e37ed1cf53d337577d14212a4870fb976a4366c693b939918d5"
SENTINEL   = "0x0000000000000000000000000000000000000001"

def analyze_safe(addr):
    o = {"address": to_checksum_address(addr)}
    o["singleton_slot0"] = C.slot_to_address(C.get_storage(addr, 0))
    o["VERSION"] = C.read_string(addr, "VERSION()")
    o["threshold"] = C.read_uint(addr, "getThreshold()")
    o["nonce"] = C.read_uint(addr, "nonce()")
    r = C.call_typed(addr, "getOwners()", [], [], ["address[]"])
    o["owners"] = [to_checksum_address(x) for x in r[0]] if r else None
    # modules
    r = C.call_typed(addr, "getModulesPaginated(address,uint256)", ["address","uint256"], [SENTINEL, 50], ["address[]","address"])
    if r:
        o["modules"] = [to_checksum_address(x) for x in r[0]]
        o["modules_next"] = to_checksum_address(r[1])
    else:
        o["modules"] = "call_failed"
    o["guard"] = C.slot_to_address(C.get_storage(addr, GUARD_SLOT))
    o["fallback_handler"] = C.slot_to_address(C.get_storage(addr, FBH_SLOT))
    o["balance_bnb_wei"] = C.get_balance(addr)
    return o

for label, a in [("owner", "0xd18d0d81b640ec77dAda51eA2178659e835caaa5"),
                 ("multisig", "0xFA990268D84EC8C4ee792B15E607C872168482Fb")]:
    print(f"===== {label} =====")
    print(json.dumps(analyze_safe(a), indent=2, default=str))
