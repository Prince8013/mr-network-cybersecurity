# دليل التركيب والتشغيل — Mr Network OSINT

خطوة بخطوة بالعربي. كل الأوامر تتكتب في نافذة الطرفية (Terminal / CMD / PowerShell).

## ١) المتطلبات

- بايثون 3.9 أو أحدث. للتأكد:
  ```
  python3 --version
  ```
  على ويندوز اكتب `python --version`.
- إنترنت عادي (الأدوات بتفتح صفحات عامة).

مفيش أي مفتاح API، ومفيش حساب، ومفيش اشتراك مدفوع.

## ٢) نسخ الوحدة لمشروعك

انسخ مجلد `mrnetwork-osint` جوّه مشروعك مباشرة:

```
مشروعك/
├── mrnetwork-osint/
│   ├── run.py
│   ├── config.json
│   ├── mrnetwork_osint/
│   ├── data/wmn-data.json
│   ├── LICENSES/
│   ├── README.md
│   └── THIRD-PARTY-NOTICES.md
└── ... باقي مشروعك
```

الوحدة مستقلة تمامًا: مفيش ملفات بتتكتب بره مجلدها، ومفيش تعارض أسماء، لأنها كلها
جوه باكيدج `mrnetwork_osint`.

## ٣) تثبيت الأدوات

كل أداة لوحدها (اختياري: ثبّت اللي محتاجه بس):

```
pip install sherlock-project
pip install maigret
pip install holehe
pip install user-scanner
```

- **PhoneInfoga**: نزّل ملف الـ binary المناسب لنظامك من صفحة الإصدارات الرسمية
  `https://github.com/sundowndev/phoneinfoga/releases`، فك الضغط، وحط الملف في مكان
  موجود في PATH (أو حدد مساره في `config.json`).
- **OTInstaller** (اختياري): اتبع صفحة التثبيت في مستودعه
  `https://github.com/otinstaller/otinstaller`.
- **WhatsMyName**: مرفق جاهز في `data/wmn-data.json`، مش محتاج تثبيت.

لو ظهرت رسالة `pip: command not found` استخدم `python3 -m pip install ...`.

## ٤) تشغيل الواجهة

```
cd mrnetwork-osint
python3 run.py
```

هتلاقي في الطرفية:

```
واجهة Mr Network OSINT شغالة على: http://127.0.0.1:8765/
```

والمتصفح هيفتح لوحده. لو ما فتحش، افتح الرابط بإيدك.

- لتغيير البورت: `python3 run.py serve --port 9000`
- من غير ما يفتح المتصفح: `python3 run.py serve --no-open`

## ٥) الاستخدام

1. اختار الأداة من الكروت (الأداة اللي مش متثبتة بيظهر عليها «مش متاح» مع سبب وطريقة التثبيت).
2. اكتب اسم المستخدم أو الإيميل أو الرقم.
3. اضبط «حد أقصى للمواقع» لو عايز فحص أسرع.
4. اضغط «شغّل الفحص» — النتيجة بتظهر لايف.
5. تصدير: زر **JSON** أو **CSV**.

### تحذير Holehe

قبل تشغيل Holehe بيظهر تحذير ولازم تعلّم على المربع إنك موافق: Holehe في بعض المواقع
بيتحقق من التسجيل عن طريق صفحة «نسيت كلمة السر»، يعني ممكن توصل رسالة إعادة تعيين
لصاحب الإيميل. كلمة السر نفسها مش بتتغير. لو الإيميل مش بتاعك، استخدم أداة تانية.

## ٦) من سطر الأوامر (من غير واجهة)

```
python3 run.py doctor
python3 run.py scan --tool sherlock --value johndoe
python3 run.py scan --tool maigret --value johndoe
python3 run.py scan --tool holehe --value you@example.com --accept-risk
python3 run.py scan --tool user_scanner --value johndoe
python3 run.py scan --tool whatsmyusername --value johndoe --max-sites 20
python3 run.py scan --tool phoneinfoga --value "+12025550123"
```

`--accept-risk` مطلوب لـ Holehe فقط، وهو نفس الموافقة اللي في الواجهة.

## ٧) الإعدادات (config.json)

| المفتاح | معناه | الافتراضي |
|---|---|---|
| `limits.max_concurrent_scans` | عدد الفحوصات في نفس الوقت | 1 |
| `limits.max_sites` | أقصى عدد مواقع في الفحص | 40 |
| `limits.delay_between_requests_ms` | التأخير بين الطلبات | 800 |
| `limits.timeout_s` | مهلة الطلب الواحد بالثواني | 12 |
| `limits.user_agent` | الهيدر اللي بيتبعت | متصفح عادي |
| `tools.<اسم>.command` | مسار مخصص للأداة لو مش في PATH | فاضي |
| `tools.<اسم>.enabled` | تقفل الأداة من الواجهة | true |

لو عايز إعدادات شخصية من غير ما تعدّل الملف الأصلي، اعمل `config.local.json` جنبه
بنفس الشكل، وهو بيتحمّل فوقه.

## ٨) حل المشاكل

| المشكلة | الحل |
|---|---|
| الأداة بتظهر «مش متاح» | ثبّتها بالأمر المكتوب في الكارت، أو حدد مسارها في `config.json` |
| البورت مشغول | `python3 run.py serve --port 9000` |
| مفيش نتايج خالص | بعض المواقع بتحجب الطلبات؛ جرّب تقلل عدد المواقع أو تزود `timeout_s` |
| Holehe بيدي 0 نتيجة | لازم `--accept-risk` أو الموافقة في الواجهة |
| الواجهة بتفتح بيضاء | شغّل من جوه مجلد `mrnetwork-osint` نفسه |
