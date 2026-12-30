import argparse, json, sys
from . import adapters, config as config_mod, registry, server as server_mod


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mrnetwork-osint", description="غلاف عربي لأدوات OSINT مفتوحة المصدر")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("serve", help="افتح الواجهة المحلية")
    s.add_argument("--host"); s.add_argument("--port", type=int); s.add_argument("--no-open", action="store_true")
    sub.add_parser("doctor", help="حالة كل أداة على الجهاز")
    sc = sub.add_parser("scan", help="تشغيل أداة من سطر الأوامر")
    sc.add_argument("--tool", required=True, choices=registry.ORDER)
    sc.add_argument("--value", default="")
    sc.add_argument("--sites", nargs="*", default=[])
    sc.add_argument("--max-sites", type=int, default=0)
    sc.add_argument("--json", action="store_true")
    sc.add_argument("--accept-risk", action="store_true", help="تأكيد التحذير (مطلوب لـ Holehe)")
    a = ap.parse_args(argv)

    if a.cmd == "doctor":
        cfg = config_mod.load()
        print("حالة الأدوات:")
        for t in adapters.status(cfg):
            mark = "متاح" if t["available"] else "مش متاح"
            print(" - %-22s %-6s %-12s %s" % (t["name"], mark, t["license"], t["how"] or t["reason_ar"]))
            if not t["available"]:
                print("      التثبيت: " + t["install_ar"])
        return 0

    if a.cmd == "scan":
        cfg = config_mod.load()
        results = []
        def emit(kind, payload):
            if kind == "result":
                results.append(payload)
                print("[+] %s: %s" % (payload.get("site"), payload.get("url")), flush=True)
            elif kind in ("log", "warning", "error"):
                print((payload or {}).get("text", ""), flush=True)
            elif kind == "meta":
                print("الخلاصة: %s نتيجة" % payload.get("found_count"), flush=True)
        opts = {"sites": a.sites, "accepted_risk": getattr(a, "accept_risk", False)}
        if a.max_sites:
            opts["max_sites"] = a.max_sites
        try:
            adapters.run(a.tool, a.value, opts, emit, cfg)
        except adapters.Unavailable as e:
            print("مش متاح: " + str(e), flush=True)
            return 2
        if a.json:
            print(json.dumps({"tool": a.tool, "value": a.value, "results": results}, ensure_ascii=False, indent=2))
        return 0

    server_mod.serve(host=getattr(a, "host", None), port=getattr(a, "port", None),
                     open_browser=False if getattr(a, "no_open", False) else None)
    return 0
