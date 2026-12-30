"""أدوات Mr Network — مكتوبة بكود المشروع نفسه، من غير أي مكتبة خارجية.

كل أداة هنا بتشتغل بـ Python ستاندرد لايبراري بس:
- DNS: عميل استعلامات DNS خام على UDP.
- TLS: فحص شهادة الموقع ومدتها وسلاسل الأسماء.
- Headers: فحص هيدرات الأمان في استجابة الموقع.
- Whois: عميل بروتوكول whois على المنفذ 43.
- RDAP: بيانات تسجيل الدومين/IP من rdap.org (مجاني، من غير مفتاح).

الترخيص: Mr Network License 1.0 — كل الحقوق محفوظة.
"""
import json, socket, ssl, struct, time, urllib.error, urllib.request
from datetime import datetime, timezone

UA = "MrNetwork-Cybersecurity/1.0 (+https://github.com/Prince8013)"
DNS_SERVERS = ["1.1.1.1", "8.8.8.8"]
QTYPES = {"A": 1, "NS": 2, "CNAME": 5, "SOA": 6, "MX": 15, "TXT": 16, "AAAA": 28, "CAA": 257}


# ─────────────────────────── DNS ───────────────────────────
def _encode_name(name):
    out = b""
    for label in name.rstrip(".").split("."):
        out += bytes([len(label)]) + label.encode("idna")
    return out + b"\x00"


def _read_name(buf, off):
    labels, jumped, seen = [], False, 0
    while True:
        if off >= len(buf):
            break
        ln = buf[off]
        if ln == 0:
            off += 1
            break
        if ln & 0xC0 == 0xC0:
            ptr = struct.unpack("!H", buf[off:off + 2])[0] & 0x3FFF
            if not jumped:
                end = off + 2
            jumped = True
            off = ptr
            seen += 1
            if seen > 20:
                break
            continue
        labels.append(buf[off + 1:off + 1 + ln].decode("utf-8", "replace"))
        off += 1 + ln
    return ".".join(labels), (end if jumped else off)


def _query(server, name, qtype, timeout=4.0):
    qid = int(time.time() * 1000) & 0xFFFF
    pkt = struct.pack("!HHHHHH", qid, 0x0100, 1, 0, 0, 0) + _encode_name(name) + struct.pack("!HH", QTYPES[qtype], 1)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        s.sendto(pkt, (server, 53))
        data, _ = s.recvfrom(4096)
    finally:
        s.close()
    rid, flags, qd, an, ns, ar = struct.unpack("!HHHHHH", data[:12])
    if rid != qid:
        raise RuntimeError("رد DNS مش متطابق")
    rcode = flags & 0x0F
    if rcode == 3:
        return [], "NXDOMAIN"
    if rcode != 0:
        return [], "RCODE_%d" % rcode
    off = 12
    for _ in range(qd):
        _, off = _read_name(data, off)
        off += 4
    answers = []
    for _ in range(an):
        name_out, off = _read_name(data, off)
        rtype, rclass, ttl, rdlen = struct.unpack("!HHIH", data[off:off + 10])
        off += 10
        rdata = data[off:off + rdlen]
        if rtype == 1:
            val = socket.inet_ntoa(rdata)
        elif rtype == 28:
            val = socket.inet_ntop(socket.AF_INET6, rdata)
        elif rtype in (2, 5):
            val, _ = _read_name(data, off)
        elif rtype == 15:
            pref = struct.unpack("!H", rdata[:2])[0]
            mx, _ = _read_name(data, off + 2)
            val = "%d %s" % (pref, mx)
        elif rtype == 16:
            parts, i = [], 0
            while i < len(rdata):
                ln = rdata[i]
                parts.append(rdata[i + 1:i + 1 + ln].decode("utf-8", "replace"))
                i += 1 + ln
            val = "".join(parts)
        elif rtype == 6:
            mname, o = _read_name(data, off)
            rname, o = _read_name(data, o)
            serial = struct.unpack("!I", data[o:o + 4])[0]
            val = "%s %s serial=%d" % (mname, rname, serial)
        elif rtype == 257:
            flags_b, tlen = rdata[0], rdata[1]
            tag = rdata[2:2 + tlen].decode("utf-8", "replace")
            val = "%s %s" % (tag, rdata[2 + tlen:].decode("utf-8", "replace").strip('"'))
        else:
            val = rdata.hex()
        answers.append({"name": name_out, "type": rtype, "ttl": ttl, "value": val})
        off += rdlen
    return answers, "NOERROR"


def dns_lookup(domain, types=("A", "AAAA", "MX", "NS", "TXT", "CAA"), emit=None):
    """استعلامات DNS مباشرة. بيرجّع dict فيه النتايج لكل نوع."""
    out, errors = {}, []
    for t in types:
        got = None
        for srv in DNS_SERVERS:
            try:
                answers, status = _query(srv, domain, t)
                got = {"status": status, "answers": answers}
                break
            except Exception as e:
                errors.append("%s/%s: %s" % (srv, t, e.__class__.__name__))
        out[t] = got or {"status": "ERROR", "answers": []}
        if emit:
            if got and got["answers"]:
                for a in got["answers"]:
                    emit("result", {"site": "%s %s" % (domain, t), "url": a["value"],
                                    "found": True, "category": "DNS"})
            elif got and got["status"] != "NOERROR":
                emit("log", {"text": "%s %s → %s" % (domain, t, got["status"])})
    return {"domain": domain, "records": out, "errors": errors}


# ─────────────────────────── TLS ───────────────────────────
def tls_check(host, port=443, emit=None):
    ctx = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=8) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as ss:
            cert = ss.getpeercert()
            proto, cipher = ss.version(), ss.cipher()
    not_after = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
    days = (not_after - datetime.now(timezone.utc)).days
    sans = [v for k, v in cert.get("subjectAltName", ()) if k == "DNS"]
    info = {
        "host": host, "port": port,
        "subject": dict(x[0] for x in cert.get("subject", ())),
        "issuer": dict(x[0] for x in cert.get("issuer", ())),
        "not_before": cert.get("notBefore"), "not_after": cert.get("notAfter"),
        "days_left": days, "sans": sans, "protocol": proto, "cipher": cipher[0] if cipher else "",
    }
    if emit:
        emit("result", {"site": host, "url": "TLS %s · %s" % (proto, info["cipher"]), "found": True, "category": "TLS"})
        emit("result", {"site": host, "url": "يصدر من: %s" % info["issuer"].get("organizationName", info["issuer"].get("commonName", "?")), "found": True, "category": "TLS"})
        emit("result", {"site": host, "url": "باقي على الانتهاء: %d يوم" % days, "found": days > 0, "category": "TLS"})
    return info


# ─────────────────────────── Headers ───────────────────────────
SECURITY_HEADERS = [
    ("strict-transport-security", "HSTS"),
    ("content-security-policy", "CSP"),
    ("x-frame-options", "منع التأطير"),
    ("x-content-type-options", "منع تخمين النوع"),
    ("referrer-policy", "سياسة المُحيل"),
    ("permissions-policy", "صلاحيات المتصفح"),
]


def header_check(url, emit=None):
    if not url.startswith("http"):
        url = "https://" + url
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            status, final, headers = r.status, r.geturl(), dict(r.headers)
    except urllib.error.HTTPError as e:
        status, final, headers = e.code, e.geturl(), dict(e.headers)
    present, missing = [], []
    low = {k.lower(): v for k, v in headers.items()}
    for key, label in SECURITY_HEADERS:
        if key in low:
            present.append({"header": key, "label": label, "value": low[key][:120]})
        else:
            missing.append({"header": key, "label": label})
    info = {"url": url, "final_url": final, "status": status, "server": low.get("server", ""),
            "present": present, "missing": missing}
    if emit:
        emit("result", {"site": final, "url": "HTTP %d" % status, "found": True, "category": "HTTP"})
        for p in present:
            emit("result", {"site": p["header"], "url": "موجود: %s" % p["label"], "found": True, "category": "Headers"})
        for m in missing:
            emit("result", {"site": m["header"], "url": "ناقص: %s" % m["label"], "found": False, "category": "Headers"})
    return info


# ─────────────────────────── Whois ───────────────────────────
def _whois(server, query, timeout=10):
    s = socket.create_connection((server, 43), timeout=timeout)
    try:
        s.sendall((query + "\r\n").encode())
        chunks = []
        while True:
            d = s.recv(4096)
            if not d:
                break
            chunks.append(d)
    finally:
        s.close()
    return b"".join(chunks).decode("utf-8", "replace")


def whois_lookup(domain, emit=None):
    domain = domain.strip().lower()
    tld = domain.rsplit(".", 1)[-1]
    refer = ""
    try:
        tld_info = _whois("whois.iana.org", tld)
        for line in tld_info.splitlines():
            if line.lower().startswith("refer:"):
                refer = line.split(":", 1)[1].strip()
                break
    except Exception:
        refer = ""
    if not refer:
        for guess in ("whois.verisign-grs.com" if tld in ("com", "net") else "", "whois.iana.org"):
            if not guess:
                continue
            try:
                _whois(guess, domain)
                refer = guess
                break
            except Exception:
                continue
    text = _whois(refer, domain) if refer else _whois("whois.iana.org", domain)
    fields = {}
    keys = ("domain name", "registrar", "creation date", "created", "registry expiry date",
            "expiry date", "expiration date", "updated date", "name server", "domain status")
    for line in text.splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        k2 = k.strip().lower()
        if k2 in keys:
            fields.setdefault(k2, []).append(v.strip())
    if emit:
        for k, vs in fields.items():
            for v in vs[:6]:
                emit("result", {"site": k, "url": v, "found": True, "category": "WHOIS"})
    return {"domain": domain, "server": refer or "whois.iana.org", "fields": fields,
            "raw_lines": len(text.splitlines())}


# ─────────────────────────── RDAP ───────────────────────────
def rdap_lookup(target, emit=None):
    kind = "ip" if all(p.isdigit() or ":" in p for p in target.replace(".", " ").split()) else "domain"
    url = "https://rdap.org/%s/%s" % (kind, target)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rdap+json"})
    with urllib.request.urlopen(req, timeout=12) as r:
        data = json.load(r)
    events = {e.get("eventAction"): e.get("eventDate") for e in data.get("events", [])}
    nameservers = [n.get("ldhName") for n in data.get("nameservers", []) if n.get("ldhName")]
    entities = []
    for e in data.get("entities", []):
        roles = e.get("roles", [])
        name = ""
        for v in (e.get("vcardArray") or [None, []])[1] if isinstance(e.get("vcardArray"), list) else []:
            if v and v[0] == "fn":
                name = v[3]
        if name:
            entities.append({"roles": roles, "name": name})
    info = {"target": target, "kind": kind, "handle": data.get("handle", ""), "status": data.get("status", []),
            "events": events, "nameservers": nameservers, "entities": entities[:8]}
    if emit:
        for k, v in events.items():
            if v:
                emit("result", {"site": k, "url": str(v)[:10], "found": True, "category": "RDAP"})
        for ns in nameservers:
            emit("result", {"site": "nameserver", "url": ns, "found": True, "category": "RDAP"})
        for e in info["entities"]:
            emit("result", {"site": ",".join(e["roles"]) or "entity", "url": e["name"], "found": True, "category": "RDAP"})
        for s in info["status"]:
            emit("result", {"site": "status", "url": s, "found": True, "category": "RDAP"})
    return info


TOOLS = {
    "mn_dns": {"fn": dns_lookup, "input": "domain", "name_ar": "فحص DNS (كودنا)",
               "desc_ar": "استعلامات DNS مباشرة (A, AAAA, MX, NS, TXT, CAA) بعميل مكتوب من الصفر على UDP، من غير أي مكتبة."},
    "mn_tls": {"fn": tls_check, "input": "domain", "name_ar": "فحص شهادة TLS (كودنا)",
               "desc_ar": "شهادة الموقع: المُصدر، الأسماء، تاريخ الانتهاء، البروتوكول والتشفير."},
    "mn_headers": {"fn": header_check, "input": "url", "name_ar": "هيدرات الأمان (كودنا)",
                   "desc_ar": "فحص هيدرات الأمان في استجابة الموقع: HSTS، CSP، منع التأطير، وغيرها."},
    "mn_whois": {"fn": whois_lookup, "input": "domain", "name_ar": "Whois (كودنا)",
                 "desc_ar": "بيانات تسجيل الدومين من سيرفرات whois الرسمية على المنفذ 43."},
    "mn_rdap": {"fn": rdap_lookup, "input": "domain", "name_ar": "RDAP (كودنا)",
                "desc_ar": "بيانات التسجيل والحالة وأسماء السيرفرات من rdap.org — مجاني ومن غير مفتاح."},
}
