# Mr Network Cybersecurity

أدوات أمن سيبراني و OSINT مفتوحة المصدر، ملفوفة بغلاف واحد وواجهة عربية RTL،
بتشتغل على جهازك من غير سيرفر مدفوع ومن غير أي API key.

- صفحة الهبوط: `site/index.html`
- دليل الأدوات والتشغيل: `site/tools.html`
- الوحدة الجاهزة للنقل لأي مشروع: `tools/mrnetwork-osint/`


## الفئات التلاتة

**١) أدوات Mr Network (مكتوبة بكود المشروع، 5 أدوات):**

| الأداة | نتيجة الاختبار الحقيقي |
|---|---|
| فحص DNS | example.com: A 172.66.147.243 / 104.20.23.154، AAAA 2606:4700:10::ac42:93f3، NS hera/elliott.ns.cloudflare.com |
| شهادة TLS | example.com: TLSv1.3، TLS_AES_256_GCM_SHA384، المُصدر Cloudflare TLS Issuing ECC CA 3، باقي 54 يوم |
| هيدرات الأمان | github.com: 5 هيدرات موجودة والناقص permissions-policy؛ example.com: الستة ناقصين |
| Whois | example.com: مسجّل 1995-08-14، ينتهي 2027-08-13، السيرفر whois.verisign-grs.com |
| RDAP | example.com: clientTransferProhibited، السيرفرات ELLIOTT وHERA على Cloudflare |

**٢) أدوات بترخيصها (7):** الجدول تحت.

**٣) الفحص الهجومي المرخّص (بإذن كتابي فقط، هدف الاختبار سيرفر محلي 127.0.0.1:9099):**

| الأداة | الرخصة | الحالة | نتيجة الاختبار |
|---|---|---|---|
| Nmap | GPL-2.0 | متحقَّق | `nmap -sT -p 9099 -Pn 127.0.0.1` → Host is up، 9099/tcp open |
| Nikto | GPL-2.0 | متحقَّق | Nikto 2.6.1: 8137 طلب، 8 ملاحظات في 5 ثواني |
| sqlmap | GPL-2.0 | لسه بيتحقق | أرشيفه ما استخرجش صح وthirdparty.six مش بيتحمّل |
| Hydra | AGPL-3.0 | لسه بيتحقق | محتاج libsybdb.so.5 مش متاحة في الساندبوكس |

أدوات DDoS وإغراق الرسائل والمكالمات وتوليد البرمجيات الضارة مستبعدة من المشروع بالكامل.

## الفئة التانية — أدوات بترخيصها (كلها متحقَّق منها)

| الأداة | الرخصة | طريقة الدخول | نتيجة الاختبار الحقيقي |
|---|---|---|---|
| Sherlock | MIT | خارجي (pip) | 4 نتائج لـ johndoe: GitHub, Reddit, Pinterest, Telegram |
| Maigret | MIT | خارجي (pip) | 73 نتيجة لـ johndoe، منها إنستجرام |
| Holehe | GPL-3.0 | خارجي (pip) | 6 مواقع من 121 لـ johndoe@example.com |
| user-scanner | MIT | خارجي (pip) | 465 نتيجة (محتاجة مراجعة — فيها إيجابيات كاذبة) |
| WhatsMyName | CC BY-SA 4.0 | ملف بيانات + فحص داخلي | 3 نتائج من 6 مواقع |
| PhoneInfoga | GPL-3.0 | باينري خارجي | 45 رابط + تحليل رقم لـ +12025550123 |
| OTInstaller | Apache-2.0 | باينري خارجي | `ot list` عرض 66 أداة، `ot doctor` شغال |

**Blackbird مستبعد**: رخصته CC BY-NC-SA 4.0 (غير تجاري)، فمفيش أي كود أو بيانات منه هنا.

## التشغيل السريع

```
cd tools/mrnetwork-osint
pip install sherlock-project maigret holehe user-scanner
python3 run.py
```

الواجهة تفتح على `http://127.0.0.1:8765`. التفاصيل الكاملة في `site/tools.html`
و`tools/mrnetwork-osint/INSTALL.md`.

## هيكل المستودع

```
mr-network-cybersecurity/
├── site/                          صفحة GitHub Pages
│   ├── index.html                 صفحة الهبوط
│   ├── tools.html                 دليل الأدوات والتشغيل
│   └── assets/                    التصميم (Cairo + Orbitron) واللقطات
├── tools/mrnetwork-osint/         الوحدة: الغلاف + الواجهة + الرخص + INSTALL
├── LICENSES/                      نصوص رخص الأطراف الثالثة
├── LICENSE                        Mr Network License 1.0 (إنجليزي، معتمد)
├── LICENSE-AR.md                  نفس الترخيص بالعربي
├── THIRD-PARTY-NOTICES.md         كل أداة ومؤلفها ورابطها ورخصتها
└── README.md
```

## التراخيص

- كود المشروع وأدوات Mr Network: **Mr Network License 1.0** — كل الحقوق محفوظة، استخدام شخصي، وممنوع النشر أو إعادة التوزيع من غير إذن كتابي. انظر `LICENSE` و`LICENSE-AR.md`.
- الأدوات الخارجية: كل أداة برخصتها — `THIRD-PARTY-NOTICES.md` و`LICENSES/`.
- Holehe وPhoneInfoga (GPL-3.0): كودهم **مش** موجود في المستودع، بيتثبتوا كأدوات
  خارجية والغلاف بيناديهم كعمليات منفصلة.
- Blackbird مستبعد لأنه غير تجاري.

## تحذير Holehe

Holehe بيتحقق من التسجيل في بعض المواقع عن طريق صفحة «نسيت كلمة السر»، فممكن
توصّل رسالة إعادة تعيين لصاحب الإيميل. كلمة السر مش بتتغير. الواجهة بتطلب تأكيد
صريح قبل تشغيله، والـ CLI محتاج `--accept-risk`.

## الاستخدام المسؤول

الأدوات دي passive: بتقرأ صفحات عامة بس. استخدمها على بياناتك أو بموافقة صريحة.
الفحص الكثيف على مواقع مش بتاعتك ممكن يخالف شروط استخدامها.

## الإشراف والتطوير

المهندس أحمد حمدي — Ahmed8013 — Mr Network.
