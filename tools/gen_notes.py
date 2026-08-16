import json, os
REPO = "/home/user/pieverse"
man = json.load(open(os.path.join(REPO, "live-state", "contract_manifest.json")))
dirmap = {"up":"UPSTREAM authority (holds power over the target)",
          "down":"DOWNSTREAM dependency (the target leans on it)",
          "both":"BOTH (dependency and authority)",
          "target":"THE AUDIT TARGET","infra":"shared infrastructure"}
for m in man:
    d = os.path.join(REPO, m["path"])
    if not os.path.isdir(d): continue
    L = []
    L.append("# " + m["name"]); L.append("")
    L.append("- **Address:** `%s`  (%s, chainid %s)" % (m["address"], m["chain"], m["chainid"]))
    L.append("- **Graph role:** " + m["role"])
    L.append("- **Direction:** " + dirmap.get(m["dir"], m["dir"]))
    L.append("- **Verified source:** " + ("yes" if m.get("verified") else "NO — see behavior recovery"))
    if m.get("compiler"): L.append("- **Compiler:** " + str(m["compiler"]))
    if m.get("file_count"): L.append("- **Source files:** %s (see `src-tree/`)" % m["file_count"])
    if m.get("implementation_field"): L.append("- **Implementation (per Etherscan):** `%s`" % m["implementation_field"])
    L.append(""); L.append("**Why it is in the trust graph:**"); L.append(""); L.append(m["why"]); L.append("")
    L.append("> See [MAP.md](../../../MAP.md) for how this fits the whole graph and")
    L.append("> [live-state/](../../../live-state/) for its current on-chain state.")
    open(os.path.join(d, "NOTE.md"), "w").write("\n".join(L) + "\n")
print("wrote", len(man), "NOTE.md files")
