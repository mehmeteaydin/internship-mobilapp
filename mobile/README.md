# Staj Yardımcısı — Flutter Mobil Uygulaması (`mobile/`)

Erciyes Üniversitesi Mühendislik Fakültesi Staj Uygulama İlkeleri (`v3.1.0`) ile uyumlu, **ReferansUI.png** tasarım dilini temel alan kurumsal mobil kullanıcı arayüzü.

## Tasarım Dili ve İlkeler
- **Kurumsal Palet:** Erciyes Laciverti (`#0F2342`), Orta Lacivert (`#16325C`), Arma Mavisi (`#1C3D72`), Arma Kırmızısı (`#C62828`) ve Temiz Sayfa Zemini (`#F3F5F8`).
- **Dokunsal (Tactile) Geçişler:** Özel `TactileScale`, `ErciyesButton`, kayan alt çizgi sekmeleri (`SmoothUnderlineTabs`), pill seçiciler (`SmoothSegmentedControl`) ve çentikli alt gezinme çubuğu (`ErciyesBottomNavBar`).
- **Zero-Retention Odaklı Akış:** Öğrenci transkriptlerinin yalnızca RAM içinde değerlendirildiğini ve sunucuda kalıcı olarak tutulmadığını vurgulayan şeffaf arayüzler.

## Dizin Yapısı
- `lib/core/theme/` — Renkler, tipografi, hareket eğrileri ve Material 3 tema tanımları.
- `lib/core/widgets/` — Erciyes vektörel arması, dalga arka planı, dokunsal butonlar, kartlar, sekmeler ve durum rozetleri.
- `lib/core/models/` & `lib/core/data/` — Backend OpenAPI şemaları (`v3.1.0`) ile uyumlu modeller ve Erciyes resmî örnek verileri.
- `lib/core/state/` — Ekranlar arası akışı yöneten `InternshipFlowController`.
- `lib/app/` — Üst çubuk, çekmece menüsü, çentikli alt gezinme çubuğu ve kabuk (`AppShell`).
- `lib/features/` — Ana Sayfa, Transkript & Uygunluk, İş Günü Takvimi, Belge Üretici, Staj Asistanı & Kural Matrisi.

## Çalıştırma
```bash
cd mobile
flutter create . --platforms=android,ios
flutter pub get
flutter test
flutter run
```
