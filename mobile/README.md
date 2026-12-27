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
flutter create . --platforms=android,ios --org edu.erciyes
flutter pub get
flutter test
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

## Android Yapılandırma ve Release Notları (`M-04`)
`mobile/android/` klasörü henüz git'e eklenmediğinden Flutter SDK kurulu ortamda oluşturulduktan sonra şu adımlar uygulanmalıdır:
1. Ana `android/app/src/main/AndroidManifest.xml` içine internet iznini ekleyin (release APK için zorunludur):
   ```xml
   <uses-permission android:name="android.permission.INTERNET"/>
   ```
2. Yerel HTTP geliştirme sunucusu için yalnızca **debug** profilinde `android/app/src/debug/res/xml/network_security_config.xml` (veya `android:usesCleartextTraffic="true"`) kullanın; release derlemelerinde HTTPS zorunluluğunu koruyun.
3. `android/app/build.gradle.kts` içindeki `applicationId` değerini `edu.erciyes.staj_yardimcisi` olarak ayarlayın.
4. Release imzalama anahtarlarını (`*.jks`, `*.keystore`, `key.properties`) ve `android/local.properties`, `android/.gradle/` çıktılarını **asla** commit etmeyin (`.gitignore` tarafından hariç tutulur).
5. Varsayılan `API_BASE_URL` platforma duyarlıdır: Android emülatörde `http://10.0.2.2:8000`, diğer platformlarda `http://localhost:8000`; üretimde `--dart-define=API_BASE_URL=https://...` ile ezilir.
