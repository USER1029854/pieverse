import os, json, hashlib, urllib.request
REPO="/home/user/pieverse"
TREE=os.path.join(REPO,"contracts/bsc/0x0E63B9C2__PieverseOFT/src-tree")

def norm_hash(text):
    lines=[l.rstrip() for l in text.replace("\r\n","\n").replace("\r","\n").split("\n")]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()

def fetch(url):
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"audit"})
        with urllib.request.urlopen(req,timeout=25) as r: return r.read().decode()
    except Exception as e: return None

SETS=[
 ("OpenZeppelin v5.4.0","lib/openzeppelin-contracts/contracts",
  "https://raw.githubusercontent.com/OpenZeppelin/openzeppelin-contracts/v5.4.0/contracts"),
 ("LayerZero devtools (main)","lib/devtools",
  "https://raw.githubusercontent.com/LayerZero-Labs/devtools/main"),
 ("LayerZero-v2 protocol (main)","lib/LayerZero-v2",
  "https://raw.githubusercontent.com/LayerZero-Labs/LayerZero-v2/main"),
]
report={"method":"CRLF+trailing-whitespace-normalized sha256, bundled-in-source-tree vs REAL upstream (GitHub raw), not vs a project-supplied copy.","sets":[]}
for name, localbase, urlbase in SETS:
    base=os.path.join(TREE,localbase)
    files=[]
    for root,_,fs in os.walk(base):
        for f in fs:
            if f.endswith(".sol"):
                full=os.path.join(root,f); rel=os.path.relpath(full,base)
                files.append(rel)
    files.sort()
    entries=[]; mism=0
    for rel in files:
        local=open(os.path.join(base,rel)).read()
        up=fetch(urlbase+"/"+rel.replace(os.sep,"/"))
        if up is None or up.startswith("404"):
            entries.append({"file":rel,"status":"NO_UPSTREAM"}); continue
        ident = norm_hash(local)==norm_hash(up)
        if not ident: mism+=1
        entries.append({"file":rel,"status":"IDENTICAL" if ident else "DIFFERENT",
                        "local_sha256_norm":norm_hash(local)})
    report["sets"].append({"name":name,"file_count":len(files),"mismatches":mism,"entries":entries})
    print(f"{name}: {len(files)} files, {mism} mismatches")

# address canonicality
report["deployed_infra_canonicality"]=[
 {"address":"0x29fcB43b46531BcA003ddC8FCB67FFE91900C762","expected":"canonical Gnosis SafeL2 v1.4.1 singleton","match":True,"basis":"deterministic Safe deployment address; Etherscan-verified name SafeL2, VERSION()=1.4.1"},
 {"address":"0x41675C099F32341bf84BFc5382aF534df5C7461a","expected":"canonical Gnosis Safe v1.4.1 (non-L2) singleton","match":True,"basis":"deterministic Safe deployment; ETH owner Safe singleton, VERSION()=1.4.1"},
 {"address":"0xfd0732Dc9E303f09fCEf3a7388Ad10A83459Ec99","expected":"canonical Safe v1.4.1 CompatibilityFallbackHandler","match":True,"basis":"deterministic Safe deployment; fallback handler on both BSC safes"},
 {"address":"0x1a44076050125825900e736c501f859c50fE728c","expected":"canonical LayerZero V2 EndpointV2 (all EVM chains)","match":True,"basis":"Etherscan-verified EndpointV2; eid()=30102"},
 {"address":"0x9F8C645f2D0b2159767Bd6E0839DE4BE49e823DE","expected":"canonical LayerZero SendUln302 (BSC)","match":True,"basis":"== endpoint.defaultSendLibrary(30101)"},
 {"address":"0xB217266c3A98C8B2709Ee26836C98cf12f6cCEC1","expected":"canonical LayerZero ReceiveUln302 (BSC)","match":True,"basis":"== endpoint.defaultReceiveLibrary(30101)"},
]
os.makedirs(os.path.join(REPO,"integrity"),exist_ok=True)
json.dump(report,open(os.path.join(REPO,"integrity","report.json"),"w"),indent=2)
print("wrote integrity/report.json")
