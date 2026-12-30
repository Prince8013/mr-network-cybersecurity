"""تشغيل الأدوات كعمليات خارجية + قراءة المخرجات.

كل أداة بتتشغّل كـ subprocess منفصل، فكود المشروع ما بيتلوّثش برخص GPL،
والأدوات بتشتغل بنفسها على جهاز المستخدم.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request
from . import kit, registry

FOUND_RE = re.compile(r"^\[\+\]\s*([^:]+?)\s*:\s*(https?://\S+)")
HOST_RE = re.compile(r"^\[\+\]\s*([a-z0-9][a-z0-9.-]+\.[a-z]{2,})\s*$")
URL_RE = re.compile(r"^\s*URL:\s*(https?://\S+)")
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]|\x1b\][^\x07]*\x07")


class Unavailable(Exception):
    pass


def which(cfg, key):
    t = registry.TOOLS[key]
    override = (cfg["tools"].get(key) or {}).get("command") or ""
    if override:
        return override if (os.path.isabs(override) or shutil.which(override)) else ""
    if t["bin"]:
        found = shutil.which(t["bin"])
        if found:
            return found
        for d in ("~/.local/bin", "/usr/local/bin", os.path.join(os.path.dirname(sys.executable), "bin")):
            cand = os.path.join(os.path.expanduser(d), t["bin"])
            if os.path.isfile(cand) and os.access(cand, os.X_OK):
                return cand
    # سكربتات الأوامر ممكن تكون جنب المكتبات (pip --target) مش في PATH
    for d in sys.path:
        if d and os.path.isdir(d):
            cand = os.path.join(d, "bin", t["bin"] or "")
            if t["bin"] and os.path.isfile(cand) and os.access(cand, os.X_OK):
                return cand
    if t["module"]:
        try:
            import importlib.util
            if importlib.util.find_spec(t["module"] + ".__main__") is not None:
                return sys.executable + " -m " + t["module"]
        except Exception:
            pass
    return ""


def status(cfg):
    out = []
    for key in registry.ORDER:
        t = registry.TOOLS[key]
        enabled = (cfg["tools"].get(key) or {}).get("enabled", True)
        if key == "whatsmyusername":
            ok = os.path.exists(cfg["_data_file"])
            out.append({"key": key, "name": t["name_ar"], "input": t["input"], "license": t["license"],
                        "author": t["author"], "url": t["url"], "available": ok, "enabled": enabled,
                        "how": cfg["_data_file"] if ok else "",
                        "reason_ar": "" if ok else "ملف البيانات data/wmn-data.json مش موجود",
                        "install_ar": t["install_ar"], "desc_ar": t["desc_ar"],
                        "warning_ar": t.get("warning_ar", ""), "confirm_ar": t.get("confirm_ar", ""),
                        "category": t.get("category", "external")})
            continue
        if t.get("category") == "own":
            out.append({"key": key, "name": t["name_ar"], "input": t["input"], "license": t["license"],
                        "author": t["author"], "url": "", "available": enabled, "enabled": enabled,
                        "how": "مدمج في الوحدة — مفيش تثبيت", "reason_ar": "",
                        "install_ar": "", "desc_ar": t["desc_ar"],
                        "warning_ar": t.get("warning_ar", ""), "confirm_ar": t.get("confirm_ar", ""),
                        "category": "own"})
            continue
        cmd = which(cfg, key)
        out.append({"key": key, "name": t["name_ar"], "input": t["input"], "license": t["license"],
                    "author": t["author"], "url": t["url"], "available": bool(cmd and enabled),
                    "enabled": enabled, "how": cmd,
                    "reason_ar": "" if cmd else "مش مثبّت على الجهاز (مفيش " + (t["bin"] or t["module"] or "") + ")",
                    "install_ar": t["install_ar"], "desc_ar": t["desc_ar"],
                    "warning_ar": t.get("warning_ar", ""), "confirm_ar": t.get("confirm_ar", ""),
                    "category": t.get("category", "external")})
    return out


def _stream(cmd, timeout, emit):
    """يشغّل الأمر وبيقرا السطور سطر بسطر."""
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                text=True, encoding="utf-8", errors="replace", bufsize=1)
    except FileNotFoundError:
        raise Unavailable("الأمر مش موجود: " + cmd[0])
    deadline = time.time() + timeout
    found = 0
    for raw in proc.stdout:
        for line in ANSI_RE.sub("", raw.replace("\r", "\n")).split("\n"):
            line = line.rstrip()
            if not line.strip() or line.startswith("[*]") or line.startswith("[-]"):
                continue
            m = FOUND_RE.match(line)
            if m:
                found += 1
                emit("result", {"site": m.group(1).strip(), "url": m.group(2).strip(), "found": True})
                continue
            m = HOST_RE.match(line)
            if m:
                found += 1
                emit("result", {"site": m.group(1), "url": "https://" + m.group(1), "found": True})
                continue
            if line.startswith("[+]"):
                continue
            emit("log", {"text": line})
        if time.time() > deadline:
            proc.kill()
            emit("log", {"text": "تم إيقاف الأداة: تعدّت المهلة المسموحة."})
            break
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
    emit("meta", {"found_count": found})
    return proc.returncode


def _run_own(tool, value, opts, emit):
    """أدوات Mr Network المكتوبة بكود المشروع نفسه."""
    fn = kit.TOOLS[tool]["fn"]
    emit("log", {"text": "أداة مكتوبة بكود Mr Network — بتشتغل محليًا من غير أي مكتبة خارجية."})
    info = fn(value, emit=emit)
    emit("meta", {"found_count": sum(1 for _ in [0]) and 0})
    emit("log", {"text": "الخلاصة: " + json.dumps(info, ensure_ascii=False, default=str)[:600]})
    return 0


def _scan_whatsmyusername(cfg, value, opts, emit):
    lim = cfg["limits"]
    with open(cfg["_data_file"], encoding="utf-8") as f:
        data = json.load(f)
    sites = [s for s in data.get("sites", []) if s.get("uri_check")]
    total = min(int(opts.get("max_sites") or lim["max_sites"]), len(sites))
    sites = sites[:total]
    delay = float(lim["delay_between_requests_ms"]) / 1000.0
    headers = {"User-Agent": lim["user_agent"],
               "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
               "Accept-Language": "en-US,en;q=0.8"}
    emit("log", {"text": "فحص %d موقع من قايمة WhatsMyName، واحد ورا التاني بتأخير %.0f مللي ثانية." % (total, delay * 1000)})
    found = 0
    for i, s in enumerate(sites, 1):
        url = s["uri_check"].replace("{account}", value)
        try:
            req = urllib.request.Request(url, headers=headers, method="GET")
            with urllib.request.urlopen(req, timeout=lim["timeout_s"]) as r:
                code = r.status
                body = r.read(300000).decode("utf-8", "replace")
            ok = (code == s.get("e_code")) and (s.get("e_string", "") in body)
        except urllib.error.HTTPError as e:
            code, ok = e.code, False
        except Exception as e:
            emit("log", {"text": "%s: تعذّر الوصول (%s)" % (s.get("name", "?"), e.__class__.__name__)})
            emit("progress", {"done": i, "total": total})
            time.sleep(delay)
            continue
        if ok:
            found += 1
            emit("result", {"site": s.get("name", url), "url": url, "found": True,
                            "category": s.get("cat", "")})
        emit("progress", {"done": i, "total": total})
        time.sleep(delay)
    emit("meta", {"found_count": found, "checked": total})
    return 0


def _scan_user_scanner(cfg, value, opts, emit):
    """user-scanner بيدي JSON منظم مع -f json -o، فبنقراه بدل ما نحلل النص."""
    cmd = which(cfg, "user_scanner")
    if not cmd:
        raise Unavailable("user-scanner مش مثبّت. pip install user-scanner")
    fd, out = tempfile.mkstemp(suffix=".json", prefix="us-")
    os.close(fd)
    args = cmd.split() + (["-e", value] if "@" in value else ["-u", value]) + ["-f", "json", "-o", out]
    emit("log", {"text": "user-scanner بيشتغل وبيحفظ النتيجة JSON مؤقتًا ثم تتقري."})
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                            encoding="utf-8", errors="replace", bufsize=1)
    deadline = time.time() + int(opts.get("timeout") or 300)
    for line in proc.stdout:
        line = line.strip()
        if line and not line.startswith("[*]"):
            emit("log", {"text": line})
        if time.time() > deadline:
            proc.kill()
            break
    proc.wait(timeout=20)
    found = 0
    rows = []
    try:
        with open(out, encoding="utf-8") as f:
            rows = json.load(f)
    except Exception:
        emit("log", {"text": "user-scanner مطلعش ملف JSON صالح — يمكن يكون اتوقف قبل ما يخلص."})
    finally:
        try:
            os.remove(out)
        except OSError:
            pass
    checked = len(rows) if isinstance(rows, list) else 0
    for r in rows if isinstance(rows, list) else []:
        if str(r.get("status", "")).lower() == "found":
            found += 1
            emit("result", {"site": r.get("site_name", ""), "url": r.get("url", ""), "found": True,
                            "category": r.get("category", "")})
    emit("meta", {"found_count": found, "checked": checked})
    return 0


def _scan_phoneinfoga(cfg, value, opts, emit):
    """PhoneInfoga بيطبع أقسام وروابط جاهزة (dorks). بنحوّل كل URL لصف."""
    cmd = which(cfg, "phoneinfoga")
    if not cmd:
        raise Unavailable("PhoneInfoga مش مثبّت. نزّل الـ binary من Releases وحطه في PATH")
    emit("log", {"text": "PhoneInfoga بيحلل الرقم محليًا وبيكوّن روابط بحث جاهزة. مفيش أي طلب بيتفتح على الرقم نفسه."})
    proc = subprocess.Popen(cmd.split() + ["scan", "-n", value], stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                            errors="replace", bufsize=1)
    deadline = time.time() + int(opts.get("timeout") or 90)
    section, found = "", 0
    for line in proc.stdout:
        s = line.rstrip("\n")
        if not s.strip():
            continue
        if not s.startswith((" ", "\t")) and s.strip().endswith(":"):
            section = s.strip().rstrip(":")
            continue
        m = URL_RE.match(s)
        if m:
            found += 1
            emit("result", {"site": section or "PhoneInfoga", "url": m.group(1), "found": True,
                            "category": section})
            continue
        emit("log", {"text": s})
        if time.time() > deadline:
            proc.kill()
            break
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
    emit("meta", {"found_count": found})
    return 0


def _scan_otinstaller(cfg, value, opts, emit):
    cmd = which(cfg, "otinstaller")
    if not cmd:
        raise Unavailable("OTInstaller مش مثبّت. اتبع صفحة التثبيت في مستودعه")
    for args in (["list"], ["doctor"], ["--version"]):
        try:
            p = subprocess.run(cmd.split() + args, capture_output=True, text=True, timeout=25)
            if p.stdout.strip():
                for line in p.stdout.splitlines()[:200]:
                    emit("log", {"text": line})
                emit("meta", {"found_count": 0})
                return 0
        except Exception:
            continue
    raise Unavailable("OTInstaller موجود لكن مفيش أمر معروف اشتغل")


def run(tool, value, opts, emit, cfg):
    """يشغّل أداة واحدة. emit(kind, payload) بتبعت الأحداث للواجهة."""
    if tool not in registry.TOOLS:
        raise Unavailable("أداة غير معروفة: " + tool)
    t = registry.TOOLS[tool]
    lim = cfg["limits"]
    defaults = {"holehe": 180, "maigret": 240, "sherlock": 300, "user_scanner": 300, "phoneinfoga": 90}
    timeout = int(opts.get("timeout") or defaults.get(tool, lim["timeout_s"] * 3))
    emit("start", {"tool": tool, "value": value, "license": t["license"], "author": t["author"]})
    if t.get("warning_ar"):
        emit("warning", {"text": t["warning_ar"]})
    if tool == "holehe" and not opts.get("accepted_risk"):
        raise Unavailable("Holehe محتاج تأكيدك الأول: الفحص ممكن يوصّل رسالة إعادة تعيين "
                          "لصاحب الإيميل في بعض المواقع.")

    if tool in kit.TOOLS:
        return _run_own(tool, value, opts, emit)
    if tool == "whatsmyusername":
        return _scan_whatsmyusername(cfg, value, opts, emit)
    if tool == "phoneinfoga":
        return _scan_phoneinfoga(cfg, value, opts, emit)
    if tool == "otinstaller":
        return _scan_otinstaller(cfg, value, opts, emit)
    if tool == "user_scanner":
        return _scan_user_scanner(cfg, value, opts, emit)

    cmd = which(cfg, tool)
    if not cmd:
        raise Unavailable(t["name_ar"] + " مش مثبّت على الجهاز. " + t["install_ar"])
    args = cmd.split()
    if tool == "sherlock":
        args += [value, "--print-found", "--no-color", "--timeout", str(int(lim["timeout_s"]))]
        for s in (opts.get("sites") or [])[: int(lim["max_sites"])]:
            args += ["--site", s]
    elif tool == "maigret":
        args += [value, "--no-color", "--no-progressbar", "--timeout", str(int(lim["timeout_s"]))]
        if opts.get("sites"):
            args += ["--site", ",".join(opts["sites"][: int(lim["max_sites"])])]
        else:
            args += ["--top-sites", str(int(opts.get("top_sites") or lim["max_sites"]))]
    elif tool == "holehe":
        args += [value, "--only-used", "--no-color"]
    return _stream(args, timeout, emit)
