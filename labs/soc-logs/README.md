# معمل تحليل السجلات (soc-logs)

حاوية بتولّد سجلات دخول فاشلة وناجحة (auth.log) + أدوات تحليل، لتمارين الفريق الأزرق.

## التشغيل
```bash
docker compose up -d
docker compose exec soc sh        # جوه الحاوية
```

## تمارين
1. `grep 'Failed password' /var/log/auth.log | wc -l` — عدد محاولات الفشل.
2. `awk '{print $11}' /var/log/auth.log | sort | uniq -c | sort -rn | head` — أكتر IP بيحاول.
3. `grep 'Accepted' /var/log/auth.log` — الدخول الناجح وسط الفشل (مؤشر اختراق).

> لم تُنفَّذ ملفات الـcompose في بيئة التطوير (مفيش Docker)؛ سكربت توليد السجلات اشتغل وتُجرّب مباشرة.
