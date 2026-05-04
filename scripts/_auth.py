"""Feishu tenant_access_token fetcher with file cache."""
import json
import os
import time
import urllib.request

CONFIG_PATH = os.path.expanduser("~/.openclaw/openclaw.json")
CACHE_TTL = 90 * 60  # 1.5h


def _load_creds():
    with open(CONFIG_PATH) as f:
        cfg = json.load(f)
    fs = cfg.get("channels", {}).get("feishu", {})
    acc = fs.get("accounts", {}).get("default", {})
    app_id = acc.get("appId") or fs.get("appId")
    app_secret = acc.get("appSecret") or fs.get("appSecret")
    if not app_id or not app_secret:
        raise RuntimeError("feishu appId/appSecret missing in openclaw.json")
    return app_id, app_secret


def _cache_path(app_id):
    return f"/tmp/feishu-tt-{app_id[-8:]}.json"


def get_tenant_token() -> str:
    app_id, app_secret = _load_creds()
    cp = _cache_path(app_id)
    try:
        with open(cp) as f:
            d = json.load(f)
        if d.get("expire_at", 0) > time.time() + 60 and d.get("token"):
            return d["token"]
    except Exception:
        pass

    body = json.dumps({"app_id": app_id, "app_secret": app_secret}).encode()
    req = urllib.request.Request(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        resp = json.loads(r.read())
    if resp.get("code") != 0:
        raise RuntimeError(f"tenant_access_token failed: {resp}")
    token = resp["tenant_access_token"]
    expire = time.time() + min(resp.get("expire", 7200), CACHE_TTL)
    try:
        with open(cp, "w") as f:
            json.dump({"token": token, "expire_at": expire}, f)
        os.chmod(cp, 0o600)
    except Exception:
        pass
    return token
