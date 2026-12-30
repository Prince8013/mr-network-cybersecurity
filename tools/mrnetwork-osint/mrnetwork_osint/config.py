import json, os

DEFAULT = {
    "server": {"host": "127.0.0.1", "port": 8765, "auto_open": True},
    "limits": {
        "max_concurrent_scans": 1,
        "max_sites": 40,
        "delay_between_requests_ms": 800,
        "timeout_s": 12,
        "user_agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    },
    "tools": {
        "sherlock": {"command": "", "enabled": True},
        "maigret": {"command": "", "enabled": True},
        "holehe": {"command": "", "enabled": True},
        "user_scanner": {"command": "", "enabled": True},
        "phoneinfoga": {"command": "", "enabled": True},
        "otinstaller": {"command": "", "enabled": True},
        "whatsmyusername": {"command": "", "enabled": True}
    },
    "data_file": "data/wmn-data.json"
}

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def _merge(a, b):
    out = dict(a)
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out

def load():
    cfg = json.loads(json.dumps(DEFAULT))
    for name in ("config.json", "config.local.json"):
        p = os.path.join(BASE, name)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                cfg = _merge(cfg, json.load(f))
    cfg["_base"] = BASE
    df = cfg.get("data_file") or "data/wmn-data.json"
    cfg["_data_file"] = df if os.path.isabs(df) else os.path.join(BASE, df)
    return cfg
