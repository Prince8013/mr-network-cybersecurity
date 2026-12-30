// هدف تدريب عمدًا فيه ثغرات — للتشغيل المحلي المعزول فقط (127.0.0.1)
const http = require('http');
const url = require('url');
const USERS = [{ u: 'admin', p: 'S3cr3t-Admin!' }, { u: 'guest', p: 'guest' }];
const LOGIN_HTML = (msg) => `<!doctype html><html dir="rtl" lang="ar"><meta charset="utf-8">
<title>Acme Portal</title><body style="font-family:sans-serif;background:#0b1017;color:#e5e7eb;padding:40px">
<h1>Acme Portal</h1>${msg || ''}
<form method="get" action="/login"><input name="u" placeholder="user"><input name="p" placeholder="pass" type="password"><button>دخول</button></form>
</body></html>`;

const server = http.createServer((req, res) => {
  const q = url.parse(req.url, true);
  const send = (code, body, type = 'text/html; charset=utf-8') => {
    res.writeHead(code, { 'Content-Type': type });
    res.end(body);
  };
  if (q.pathname === '/') return send(200, LOGIN_HTML(''));
  if (q.pathname === '/login') {
    const u = q.query.u || '', p = q.query.p || '';
    // ثغرة مقصودة: دمج المدخلات في شرط نصي بدون تعقيم (SQLi منطقي)
    const sql = `SELECT * FROM users WHERE user='${u}' AND pass='${p}'`;
    const bypass = /'\s*or\s*'?1'?\s*=\s*'?1/i.test(u + ' ' + p) || /'\s*or\s*1\s*=\s*1/i.test(u + ' ' + p);
    const ok = bypass || USERS.some(x => x.u === u && x.p === p);
    if (ok) return send(200, LOGIN_HTML('<p style="color:#00ff88">مرحبًا ' + (u || 'admin') + ' — تم الدخول (الاستعلام: <code>' + sql + '</code>)</p>'));
    return send(401, LOGIN_HTML('<p style="color:#ff3c5a">بيانات غلط</p><p><code>' + sql + '</code></p>'));
  }
  if (q.pathname === '/search') {
    // ثغرة مقصودة: انعكاس المدخل بدون تهريب (XSS)
    return send(200, LOGIN_HTML('<h2>نتائج البحث عن: ' + (q.query.q || '') + '</h2>'));
  }
  if (q.pathname === '/admin') {
    // ثغرة مقصودة: تحكم وصول مكسور — الصفحة مفتوحة بدون أي مصادقة
    return send(200, LOGIN_HTML('<h2>لوحة الإدارة</h2><p>مستخدمون: ' + USERS.map(x => x.u).join(', ') + '</p>'));
  }
  if (q.pathname === '/.env') return send(200, 'DB_PASSWORD=S3cr3t-Admin!\nAPI_KEY=demo-key-123\n', 'text/plain');
  send(404, 'not found', 'text/plain');
});
server.listen(process.env.PORT || 3000, '0.0.0.0', () => console.log('web-target on :' + (process.env.PORT || 3000)));
