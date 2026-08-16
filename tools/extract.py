"""
extract.py — extract an Etherscan getsourcecode result into a real file tree.
Handles: standard-json ({{...}}), multi-file json ({...}), single-file .sol.
Usage: python3 extract.py <address> <outdir> [chainid]
Writes source files under <outdir>/src-tree/, plus metadata.json + abi.json.
Prints a JSON summary to stdout.
"""
import json, os, sys, re
import chainlib as C

def safe_relpath(p):
    # Normalize a source "path" key into a safe relative path
    p = p.replace("\\", "/")
    # strip leading protocol-like or absolute markers
    p = re.sub(r'^[a-zA-Z]:', '', p)
    parts = [seg for seg in p.split("/") if seg not in ("", ".", "..")]
    if not parts:
        parts = ["Contract.sol"]
    return "/".join(parts)

def extract(address, outdir, chainid=C.CHAINID):
    src = C.get_source(address, chainid)
    if not src:
        return {"error": "no source", "address": address}
    os.makedirs(outdir, exist_ok=True)
    tree = os.path.join(outdir, "src-tree")
    os.makedirs(tree, exist_ok=True)

    raw = src.get("SourceCode", "") or ""
    name = src.get("ContractName", "") or "Unknown"
    files_written = []

    parsed = None
    if raw.strip().startswith("{{") and raw.strip().endswith("}}"):
        # standard-json input, wrapped in extra braces
        try:
            parsed = json.loads(raw.strip()[1:-1])
        except Exception as e:
            parsed = None
    elif raw.strip().startswith("{"):
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = None

    if parsed is not None and isinstance(parsed, dict) and "sources" in parsed:
        for path, obj in parsed["sources"].items():
            rel = safe_relpath(path)
            content = obj.get("content", "") if isinstance(obj, dict) else str(obj)
            full = os.path.join(tree, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w") as f:
                f.write(content)
            files_written.append(rel)
        settings = parsed.get("settings", {})
    elif parsed is not None and isinstance(parsed, dict):
        # multi-file format: {path: {content:...}} directly, OR {path: source}
        for path, obj in parsed.items():
            rel = safe_relpath(path)
            content = obj.get("content", "") if isinstance(obj, dict) else str(obj)
            full = os.path.join(tree, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w") as f:
                f.write(content)
            files_written.append(rel)
        settings = {}
    else:
        # single-file plain source
        rel = f"{name}.sol"
        with open(os.path.join(tree, rel), "w") as f:
            f.write(raw)
        files_written.append(rel)
        settings = {}

    # ABI
    abi_raw = src.get("ABI", "")
    if abi_raw and abi_raw != "Contract source code not verified":
        try:
            abi = json.loads(abi_raw)
            with open(os.path.join(outdir, "abi.json"), "w") as f:
                json.dump(abi, f, indent=2)
        except Exception:
            pass

    # metadata
    meta = {
        "address": C.to_checksum_address(address),
        "chainid": chainid,
        "ContractName": name,
        "CompilerVersion": src.get("CompilerVersion"),
        "OptimizationUsed": src.get("OptimizationUsed"),
        "Runs": src.get("Runs"),
        "EVMVersion": src.get("EVMVersion"),
        "LicenseType": src.get("LicenseType"),
        "Proxy": src.get("Proxy"),
        "Implementation": src.get("Implementation"),
        "ConstructorArguments": src.get("ConstructorArguments"),
        "EvmVersion": src.get("EVMVersion"),
        "files": sorted(files_written),
    }
    with open(os.path.join(outdir, "metadata.json"), "w") as f:
        json.dump(meta, f, indent=2)

    return {"address": meta["address"], "name": name, "file_count": len(files_written),
            "files": sorted(files_written), "verified": True,
            "compiler": src.get("CompilerVersion"),
            "proxy_flag": src.get("Proxy"),
            "implementation_field": src.get("Implementation")}

if __name__ == "__main__":
    addr = sys.argv[1]
    outdir = sys.argv[2]
    chainid = int(sys.argv[3]) if len(sys.argv) > 3 else C.CHAINID
    print(json.dumps(extract(addr, outdir, chainid), indent=2))
