# إشعارات الأطراف الثالثة — Mr Network OSINT

كل أداة بتتثبت على جهاز المستخدم وبتتشغّل كعملية خارجية (subprocess).
كود الغلاف والواجهة وأدوات Mr Network ملك المهندس أحمد حمدي ومرخّص بموجب **Mr Network License 1.0** (كل الحقوق محفوظة — استخدام شخصي، وممنوع النشر أو إعادة التوزيع من غير إذن كتابي). النص الكامل في LICENSE (إنجليزي) وLICENSE-AR.md (عربي).
ومش بيحتوي على أي سطر من كود الأدوات دي. النصوص الكاملة للرخص في مجلد LICENSES/.

| الأداة | الرخصة | المؤلف | الرابط | النص الكامل |
|---|---|---|---|---|
| Sherlock | MIT | Sherlock Project | https://github.com/sherlock-project/sherlock | LICENSES/MIT-sherlock.txt |
| Maigret | MIT | Soxoj | https://github.com/soxoj/maigret | LICENSES/MIT-maigret.txt |
| Holehe | GPL-3.0 | megadose (Romain Faroux) | https://github.com/megadose/holehe | LICENSES/GPL-3.0.txt |
| PhoneInfoga | GPL-3.0 | sundowndev | https://github.com/sundowndev/phoneinfoga | LICENSES/GPL-3.0.txt |
| user-scanner | MIT | Kaif (kaifcodec) | https://github.com/kaifcodec/user-scanner | LICENSES/MIT-user-scanner.txt |
| OTInstaller | Apache-2.0 | OTInstaller | https://github.com/otinstaller/otinstaller | LICENSES/Apache-2.0.txt |
| قايمة بيانات WhatsMyName | CC BY-SA 4.0 | Micah Hoffman ومساهمون | https://github.com/WebBreacher/WhatsMyName | LICENSES/CC-BY-SA-4.0.txt |
| خط Cairo | SIL Open Font License 1.1 | Mohamed Gaber ومساهمون | https://github.com/google/fonts/tree/main/ofl/cairo | LICENSES/OFL-Cairo.txt |
| خط Orbitron | SIL Open Font License 1.1 | Matt McInerney | https://github.com/google/fonts/tree/main/ofl/orbitron | LICENSES/OFL-Orbitron.txt |

## ملاحظات الترخيص

- **Holehe** و**PhoneInfoga** برخصة GPL-3.0. عشان كده **كودهم مش موجود في هذا المستودع**،
  ومش بيتم نسخه أو تعديله أو ربطه (linking) بالكود بتاعنا. بيتثبتوا كأدوات مستقلة على
  جهاز المستخدم، والغلاف بيناديهم كأوامر خارجية فقط. لو حبيت توزّع نسخة معدّلة منهم،
  التوزيع ده بيخضع لـ GPL-3.0.
- **قايمة WhatsMyName** برخصة CC BY-SA 4.0: ملف البيانات موجود لوحده في
  `data/wmn-data.json` ومعاه نسب المؤلف ورخصته جوه الملف نفسه، مش مخلوط بكود المشروع.
  أي تعديل أو إعادة توزيع للملف ده بيخضع لنفس الرخصة CC BY-SA 4.0 مع ذكر المصدر.
- **OTInstaller** برخصة Apache-2.0، وبيستخدم كأداة خارجية لعرض/تثبيت 66 أداة CLI مفتوحة.
- الخطوط (Cairo وOrbitron) مضمّنة محليًا في `docs/assets/fonts/` برخصة SIL OFL 1.1، عشان الصفحة تفضل بنفس الشكل من غير إنترنت.
- **Blackbird مستبعد بالكامل** لأنه برخصة CC BY-NC-SA 4.0 (غير تجاري)، ومفيش أي كود أو
  بيانات منه في هذا المشروع.
- ما فيش أي كود أو ملف في المشروع ده برخصة MIT وهو في الحقيقة GPL أو العكس.
