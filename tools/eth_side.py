import chainlib as C, json, urllib.request
from eth_utils import keccak, to_checksum_address
from eth_abi import decode as abi_decode

T = "0x0e63b9c287e32a05e6b9ab8ee8df88a2760225a9"
ETH_RPCS = ["https://ethereum-rpc.publicnode.com", "https://eth.llamarpc.com",
            "https://rpc.ankr.com/eth", "https://cloudflare-eth.com", "https://eth.drpc.org"]
_id=[0]
def erpc(method, params, timeout=30):
    _id[0]+=1
    payload={"jsonrpc":"2.0","method":method,"params":params,"id":_id[0]}
    last=None
    for ep in ETH_RPCS:
        try:
            req=urllib.request.Request(ep,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json","User-Agent":"Mozilla/5.0"})
            with urllib.request.urlopen(req,timeout=timeout) as r:
                j=json.loads(r.read().decode())
            if "error" in j: last=j["error"]; continue
            return j.get("result")
        except Exception as e:
            last=e; continue
    raise RuntimeError(f"erpc {method}: {last}")

def ecall(to,sig,argtypes,args,rettypes):
    data="0x"+keccak(text=sig)[:4].hex()+(__import__('eth_abi').encode(argtypes,args).hex() if argtypes else "")
    try:
        res=erpc("eth_call",[{"to":to,"data":data},"latest"])
    except Exception: return None
    if not res or res=="0x": return None
    try: return abi_decode(rettypes,bytes.fromhex(res[2:]))
    except Exception: return None

out={"eth_twin":to_checksum_address(T)}
# code present on ETH?
code=erpc("eth_getCode",[T,"latest"])
out["has_code_on_eth"]=code not in (None,"0x")
out["eth_codehash"]="0x"+keccak(bytes.fromhex(code[2:])).hex() if code and code!="0x" else None

# core state on ETH
core={}
for sig,ret,key in [("name()",["string"],"name"),("symbol()",["string"],"symbol"),
    ("decimals()",["uint8"],"decimals"),("totalSupply()",["uint256"],"totalSupply"),
    ("supplyAllChains()",["uint256"],"supplyAllChains"),("MAX_SUPPLY()",["uint256"],"MAX_SUPPLY"),
    ("transferAllowedTime()",["uint256"],"transferAllowedTime"),("ETA()",["uint256"],"ETA"),
    ("owner()",["address"],"owner"),("multisig()",["address"],"multisig"),
    ("endpoint()",["address"],"endpoint"),("areTransfersAllowed()",["bool"],"areTransfersAllowed")]:
    r=ecall(T,sig,[],[],ret)
    v=r[0] if r else None
    if ret==["address"] and v: v=to_checksum_address(v)
    core[key]=v
out["core"]=core

# peers on ETH (which remote chains can mint on ETH / does ETH peer BSC?)
peers={}
for eid,name in {30101:"Ethereum",30102:"BSC",30110:"Arbitrum",30111:"Optimism",30184:"Base",30106:"Avalanche",30109:"Polygon"}.items():
    r=ecall(T,"peers(uint32)",["uint32"],[eid],["bytes32"])
    if r and int.from_bytes(r[0],"big")!=0:
        peers[eid]={"name":name,"addr":to_checksum_address("0x"+r[0][-20:].hex())}
out["eth_peers"]=peers

# Etherscan V2 chainid=1 : source, creation, logs (all free on mainnet)
src=C.get_source(T,1)
out["eth_source_name"]=src.get("ContractName") if src else None
out["eth_source_compiler"]=src.get("CompilerVersion") if src else None
out["eth_verified"]=bool(src and src.get("SourceCode"))
cr=C.get_creation(T,1)
if isinstance(cr,list) and cr:
    out["eth_deployer"]=to_checksum_address(cr[0]["contractCreator"])
    out["eth_creation_tx"]=cr[0]["txHash"]

# ETH logs: MinterUpdated, OwnershipTransferred, WhitelistUpdated, PeerSet (free on mainnet)
def es_logs(sig):
    topic="0x"+keccak(text=sig).hex()
    j=C.es("logs","getLogs",chainid=1,address=T,topic0=topic,fromBlock=0,toBlock="latest")
    return j.get("result") if j.get("status")=="1" else j.get("message")
for sig in ["MinterUpdated(address,bool)","OwnershipTransferred(address,address)","WhitelistUpdated(address,bool)","PeerSet(uint32,bytes32)","TransferAllowedTimeUpdated(uint256)"]:
    r=es_logs(sig)
    out.setdefault("eth_logs",{})[sig]= r if isinstance(r,str) else [{"data":l["data"],"topics":l["topics"],"block":int(l["blockNumber"],16),"tx":l["transactionHash"]} for l in r]
print(json.dumps(out,indent=2,default=str))
json.dump(out,open("eth_side.json","w"),indent=2,default=str)
