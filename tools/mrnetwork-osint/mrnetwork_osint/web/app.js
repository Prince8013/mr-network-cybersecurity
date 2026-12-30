let TOOLS = [], current = null, jobId = null, count = 0, es = null;
const $ = (id) => document.getElementById(id);
const GROUP_TITLES = { own: 'أدوات Mr Network — مكتوبة بكودنا', external: 'أدوات بترخيصها — خارجية' };

function pill(text, cls) {
  const s = document.createElement('span');
  s.className = 'pill ' + (cls || '');
  s.textContent = text;
  return s;
}

function toolCard(t) {
  const el = document.createElement('div');
  el.className = 'tool' + (t.category === 'own' ? ' own' : '');
  el.dataset.key = t.key;
  const h = document.createElement('h3');
  h.append(document.createTextNode(t.name));
  h.append(pill(t.available ? 'متاح' : 'مش متاح', t.available ? 'on' : 'off'));
  el.append(h);
  const p = document.createElement('p');
  p.textContent = t.desc_ar;
  el.append(p);
  const lic = document.createElement('div');
  lic.className = 'tag-list';
  const tg = document.createElement('span');
  tg.className = 'tag';
  tg.textContent = t.license;
  lic.append(tg);
  const tg2 = document.createElement('span');
  tg2.className = 'tag';
  tg2.textContent = t.category === 'own' ? 'كودنا' : 'خارجي';
  lic.append(tg2);
  el.append(lic);
  if (!t.available) {
    const w = document.createElement('p');
    w.className = 'missing';
    w.textContent = t.reason_ar + ' — ' + t.install_ar;
    el.append(w);
  }
  el.onclick = () => select(t.key);
  return el;
}

async function loadStatus() {
  const d = await (await fetch('/api/status')).json();
  TOOLS = d.tools;
  const box = $('tools');
  box.innerHTML = '';
  ['own', 'external'].forEach((cat) => {
    const group = TOOLS.filter((t) => (t.category || 'external') === cat);
    if (!group.length) return;
    const head = document.createElement('div');
    head.className = 'group-head';
    head.innerHTML = '<span class="section-tag">' + (cat === 'own' ? 'الفئة الأولى' : 'الفئة التانية') + '</span><span class="group-name">' + GROUP_TITLES[cat] + '</span>';
    box.append(head);
    const grid = document.createElement('div');
    grid.className = 'tools';
    group.forEach((t) => grid.append(toolCard(t)));
    box.append(grid);
  });
  const ul = $('licenses');
  ul.innerHTML = '';
  TOOLS.forEach((t) => {
    const li = document.createElement('li');
    li.append(document.createTextNode(t.name + ' — ' + t.license + ' — ' + t.author));
    if (t.url) {
      li.append(document.createTextNode(' — '));
      const a = document.createElement('a');
      a.href = t.url;
      a.textContent = t.url;
      a.target = '_blank';
      a.rel = 'noreferrer';
      li.append(a);
    } else {
      li.append(document.createTextNode(' — كود المشروع'));
    }
    ul.append(li);
  });
  const first = TOOLS.find((t) => t.available) || TOOLS[0];
  if (first) select(first.key);
}

function select(key) {
  current = TOOLS.find((t) => t.key === key);
  document.querySelectorAll('.tool').forEach((el) => el.classList.toggle('active', el.dataset.key === key));
  $('value').placeholder = current.input === 'email' ? 'name@example.com'
    : current.input === 'phone' ? '+20 100 801 3940'
    : current.input === 'url' ? 'https://example.com'
    : current.input === 'none' ? 'مش محتاج قيمة — اضغط شغّل'
    : current.input === 'domain' ? 'example.com'
    : 'johndoe';
  const w = $('warn');
  if (current.warning_ar) {
    w.hidden = false;
    w.textContent = 'تنبيه: ' + current.warning_ar;
  } else {
    w.hidden = true;
  }
  const cb = $('confirmBox');
  if (current.confirm_ar) {
    cb.hidden = false;
    $('confirmText').textContent = current.confirm_ar;
    $('confirmChk').checked = false;
  } else {
    cb.hidden = true;
    $('confirmChk').checked = true;
  }
  const labels = { email: 'بريد إلكتروني', phone: 'رقم تليفون', none: 'مفيش', url: 'رابط', domain: 'نطاق', username: 'اسم مستخدم' };
  $('hint').textContent = 'المدخل المطلوب: ' + (labels[current.input] || 'اسم مستخدم');
}

function reset() {
  count = 0;
  $('counter').textContent = '';
  $('log').textContent = '';
  document.querySelector('#results tbody').innerHTML = '';
  $('expJson').disabled = true;
  $('expCsv').disabled = true;
  if (es) { es.close(); es = null; }
}

$('form').onsubmit = async (e) => {
  e.preventDefault();
  if (!current) return;
  const value = $('value').value.trim();
  if (current.input !== 'none' && !value) { $('state').textContent = 'اكتب القيمة الأول.'; return; }
  if (current.confirm_ar && !$('confirmChk').checked) {
    $('state').textContent = 'لازم توافق على التحذير الأول قبل تشغيل ' + current.name + '.';
    return;
  }
  reset();
  $('state').textContent = 'شغال...';
  $('run').disabled = true;
  const r = await fetch('/api/scan', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ tool: current.key, value, opts: { max_sites: Number($('maxSites').value) || 40, accepted_risk: $('confirmChk').checked } })
  });
  const d = await r.json();
  if (!r.ok) { $('state').textContent = d.error || 'خطأ'; $('run').disabled = false; return; }
  jobId = d.id;
  es = new EventSource('/api/stream?id=' + jobId);
  es.onmessage = (ev) => handle(JSON.parse(ev.data));
  es.onerror = () => { if (es) { es.close(); es = null; } $('run').disabled = false; };
};

function handle(ev) {
  const d = ev.data || {};
  if (ev.kind === 'result') {
    count++;
    const tr = document.createElement('tr');
    const td1 = document.createElement('td');
    td1.textContent = d.site || '';
    const td2 = document.createElement('td');
    if (d.url) {
      const a = document.createElement('a');
      a.href = d.url.startsWith('http') ? d.url : '#';
      a.textContent = d.url;
      a.target = '_blank';
      a.rel = 'noreferrer';
      td2.append(a);
    }
    const td3 = document.createElement('td');
    td3.textContent = d.found ? 'موجود' : 'مش موجود';
    td3.className = d.found ? 'yes' : 'no';
    tr.append(td1, td2, td3);
    document.querySelector('#results tbody').append(tr);
    $('counter').textContent = '— ' + count + ' نتيجة';
  } else if (ev.kind === 'log' || ev.kind === 'warning') {
    $('log').textContent += (d.text || '') + '\n';
    $('log').scrollTop = $('log').scrollHeight;
  } else if (ev.kind === 'error') {
    $('log').textContent += 'خطأ: ' + (d.text || '') + '\n';
    $('state').textContent = 'مش متاح أو حصل خطأ — شوف السجل.';
  } else if (ev.kind === 'meta') {
    if (d.found_count !== undefined) $('counter').textContent = '— ' + d.found_count + ' نتيجة';
  } else if (ev.kind === 'done') {
    $('state').textContent = d.error ? 'خلص بخطأ' : ('خلص — ' + (d.found || 0) + ' نتيجة');
    $('run').disabled = false;
    $('expJson').disabled = false;
    $('expCsv').disabled = false;
    if (es) { es.close(); es = null; }
  }
}

$('expJson').onclick = () => { if (jobId) location.href = '/api/export?id=' + jobId + '&fmt=json'; };
$('expCsv').onclick = () => { if (jobId) location.href = '/api/export?id=' + jobId + '&fmt=csv'; };

document.documentElement.classList.add('js');
const reveal = document.querySelectorAll('.reveal');
if ('IntersectionObserver' in window) {
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { threshold: 0.1 });
  reveal.forEach((el) => { el.classList.add('in'); io.observe(el); });
} else {
  reveal.forEach((el) => el.classList.add('in'));
}

loadStatus();
