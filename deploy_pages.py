#!/usr/bin/env python3
"""Deploy site/dist to Cloudflare Pages project leonida-daily via the
Muse Cloudflare connector (direct upload flow used by wrangler).

Assets are fetched by the execute JS from the public GitHub repo
(raw.githubusercontent.com), so each API call stays small regardless
of image size — fewer approval cards. Push to GitHub BEFORE deploying.
"""
import base64, json, mimetypes, os, subprocess, sys
sys.path.insert(0, "/tmp/pylibs")
from blake3 import blake3

DIST = os.path.join(os.path.dirname(__file__), "site", "dist")
RAW = ("https://raw.githubusercontent.com/luanalouisesebastiana-cpu/"
       "leonida-daily/main/site/dist")
manifest, files = {}, []
for root, _dirs, names in os.walk(DIST):
    for name in sorted(names):
        full = os.path.join(root, name)
        rel = "/" + os.path.relpath(full, DIST)
        data = open(full, "rb").read()
        b64 = base64.b64encode(data).decode()
        ext = name.rsplit(".", 1)[-1] if "." in name else ""
        key = blake3((b64 + ext).encode()).hexdigest()[:32]
        manifest[rel] = key
        files.append({"path": rel, "key": key,
                      "contentType": mimetypes.guess_type(name)[0]
                      or "application/octet-stream"})

def run_js(js):
    out = subprocess.run(
        ["/opt/hatch/bin/cloudflare", "execute", "--arguments-json",
         json.dumps({"code": js})],
        capture_output=True, text=True, timeout=600)
    print(out.stdout[-3000:])
    if out.stderr:
        print(out.stderr[-500:], file=sys.stderr)
    if '"isError":true' in out.stdout or out.returncode != 0:
        raise SystemExit("deploy falhou, ver saída acima")
    return out.stdout

TOKEN_JS = """
  const tok = await cloudflare.request({method:"GET",
    path:`/accounts/${accountId}/pages/projects/leonida-daily/upload-token`});
  const H = {Authorization:`Bearer ${tok.result.jwt}`,
             "Content-Type":"application/json"};
"""

BATCH = 4
for i in range(0, len(files), BATCH):
    batch = files[i:i + BATCH]
    js = """
async () => {
  const FILES = %s;
  const RAW = %s;
  %s
  const hashes = FILES.map(f => f.key);
  let r = await fetch("https://api.cloudflare.com/client/v4/pages/assets/check-missing",
    {method:"POST", headers:H, body:JSON.stringify({hashes})});
  let j = await r.json();
  if (!j.success) return {step:"check-missing", status:r.status, j};
  const missing = new Set(j.result);
  const todo = [];
  for (const f of FILES) {
    if (!missing.has(f.key)) continue;
    const res = await fetch(RAW + f.path);
    if (!res.ok) return {step:"fetch-github", path:f.path, status:res.status};
    const buf = new Uint8Array(await res.arrayBuffer());
    let bin = "";
    for (let k = 0; k < buf.length; k += 8192)
      bin += String.fromCharCode.apply(null, buf.subarray(k, k + 8192));
    todo.push({key:f.key, value:btoa(bin),
               metadata:{contentType:f.contentType}, base64:true});
  }
  if (todo.length) {
    r = await fetch("https://api.cloudflare.com/client/v4/pages/assets/upload",
      {method:"POST", headers:H, body:JSON.stringify(todo)});
    j = await r.json();
    if (!j.success) return {step:"upload", status:r.status, j};
  }
  r = await fetch("https://api.cloudflare.com/client/v4/pages/assets/upsert-hashes",
    {method:"POST", headers:H, body:JSON.stringify({hashes})});
  j = await r.json();
  if (!j.success) return {step:"upsert-hashes", status:r.status, j};
  return {batch:%d, uploaded:todo.length, total:FILES.length};
}
""" % (json.dumps(batch), json.dumps(RAW), TOKEN_JS, i // BATCH)
    run_js(js)

js = """
async () => {
  const form = new FormData();
  form.append("manifest", JSON.stringify(%s));
  form.append("branch", "main");
  const dep = await cloudflare.request({method:"POST",
    path:`/accounts/${accountId}/pages/projects/leonida-daily/deployments`, body:form});
  return {deployment_id: dep.result.id, url: dep.result.url,
          environment: dep.result.environment, stage: dep.result.latest_stage};
}
""" % json.dumps(manifest)
run_js(js)
