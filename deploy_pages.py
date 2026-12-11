#!/usr/bin/env python3
"""Deploy site/dist to Cloudflare Pages project leonida-daily via the
Muse Cloudflare connector (direct upload flow used by wrangler).
Assets embedded in batches (fetch externo no execute retorna 403);
cada chamada gera um cartão de aprovação."""
import base64, json, mimetypes, os, subprocess, sys
sys.path.insert(0, "/tmp/pylibs")
from blake3 import blake3

DIST = os.path.join(os.path.dirname(__file__), "site", "dist")
manifest, assets = {}, []
for root, _dirs, files in os.walk(DIST):
    for name in sorted(files):
        full = os.path.join(root, name)
        rel = "/" + os.path.relpath(full, DIST)
        data = open(full, "rb").read()
        b64 = base64.b64encode(data).decode()
        ext = name.rsplit(".", 1)[-1] if "." in name else ""
        key = blake3((b64 + ext).encode()).hexdigest()[:32]
        manifest[rel] = key
        assets.append({"key": key, "value": b64,
                       "metadata": {"contentType":
                                    mimetypes.guess_type(name)[0]
                                    or "application/octet-stream"},
                       "base64": True})

def run_js(js):
    out = subprocess.run(
        ["/opt/hatch/bin/cloudflare", "execute", "--arguments-json",
         json.dumps({"code": js})],
        capture_output=True, text=True, timeout=600)
    print(out.stdout[-2000:], flush=True)
    if '"isError":true' in out.stdout or '"step":' in out.stdout:
        raise SystemExit("deploy falhou, ver saída acima")
    return out.stdout

TOKEN_JS = """
  const tok = await cloudflare.request({method:"GET",
    path:`/accounts/${accountId}/pages/projects/leonida-daily/upload-token`});
  const H = {Authorization:`Bearer ${tok.result.jwt}`,
             "Content-Type":"application/json"};
"""

# 1 chamada só para saber o que falta (hashes são pequenos);
# depois sobe só os faltantes. Reduz os cartões de aprovação.
js = """
async () => {
  %s
  const hashes = %s;
  const r = await fetch("https://api.cloudflare.com/client/v4/pages/assets/check-missing",
    {method:"POST", headers:H, body:JSON.stringify({hashes})});
  const j = await r.json();
  if (!j.success) return {step:"check-missing", status:r.status, j};
  return {missing: j.result};
}
""" % (TOKEN_JS, json.dumps([a["key"] for a in assets]))
out = run_js(js)
import re
m = re.search(r'"missing":\s*\[([^\]]*)\]', out.replace('\\"', '"'))
missing = set(re.findall(r'[0-9a-f]{32}', m.group(1))) if m else set()
assets = [a for a in assets if a["key"] in missing]
print(f"{len(assets)} arquivos faltando para subir", flush=True)

batches, cur, size = [], [], 0
for a in assets:
    if size + len(a["value"]) > 90000 and cur:
        batches.append(cur); cur, size = [], 0
    cur.append(a); size += len(a["value"])
if cur:
    batches.append(cur)
print(f"{len(assets)} arquivos em {len(batches)} lotes", flush=True)

for i, batch in enumerate(batches):
    js = """
async () => {
  const ASSETS = %s;
  %s
  const hashes = ASSETS.map(a => a.key);
  let r = await fetch("https://api.cloudflare.com/client/v4/pages/assets/check-missing",
    {method:"POST", headers:H, body:JSON.stringify({hashes})});
  let j = await r.json();
  if (!j.success) return {step:"check-missing", status:r.status, j};
  const missing = new Set(j.result);
  const todo = ASSETS.filter(a => missing.has(a.key));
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
  return {batch:%d, uploaded:todo.length, total:ASSETS.length};
}
""" % (json.dumps(batch), TOKEN_JS, i)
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
print("DEPLOY OK")
