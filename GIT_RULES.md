# Git & GitHub Çalışma Kuralları (`internship-mobilapp`)

**Ekip:** Tuncay Çelikkanat, Mehmet Emin Aydın, Kerem Acar  
**Amaç:** Branch karmaşasını, kayıp/unutulmuş PR'ları, yanlış tabandan açılan dalları, çifte commit'leri ve kişisel veri (PII) sızıntılarını kalıcı olarak önlemek.

---

## 1. Kalıcı Branch Mimarisi

Repository içinde **yalnızca 2 kalıcı branch** bulunur:
- **`main`:** Yalnızca test edilmiş, kararlı sürümler (release'ler).
- **`develop`:** Tüm ekibin günlük entegrasyon yaptığı ana geliştirme branch'i.

### Kırmızı Çizgiler
1. **Yeni geliştirme branch'i DAİMA güncel `develop` üzerinden açılır.**  
   ❌ `main` üzerinden `feat/*` veya `fix/*` açmak yasaktır (yalnızca acil üretim hatası için `hotfix/*` istisnası hariç).
2. **`main` ve `develop` dallarına doğrudan `git push` yasaktır.** Her değişiklik Pull Request (PR) ile girer.
3. **`main` ve `develop` geçmişi ASLA yeniden yazılmaz** (`git push --force`, `git reset --hard` sonrası force push, `rebase` yasak).

---

## 2. Branch İsimlendirme ve Kapsam Kuralı

Format: `<tip>/<geliştirici>-<kısa-konu>` (küçük harf, tire ile ayrılmış)

- `feat/<isim>-<konu>` — Yeni özellik (`feat/kerem-mobile-pdf-upload`, `feat/tuncay-public-calendar`)
- `fix/<isim>-<konu>` — Hata düzeltmesi (`fix/tuncay-mobile-app-shell`)
- `chore/<isim>-<konu>` — Konfigürasyon, temizlik, bağımlılık (`chore/mehmetemin-mock-cleanup`)
- `hotfix/<isim>-<konu>` — Yalnızca `main` üzerindeki acil üretim hatası

### Tek İş = Tek Branch (Anti-Stacking Kuralı)
- Bir feature branch'inin içinden başka bir feature branch'i açma (branch zincirleme / stacking yapma).
- Önceki iş PR ile `develop`'a merge edilmeden yeni işe geçilecekse bile yeni branch'i **güncel `origin/develop`** üzerinden aç.

---

## 3. Tutarlı Merge Stratejisi

Daha önce `Squash` ve `Merge commit` karışık kullanıldığı için Network Graph'ta çifte commit'ler ve eşdeğer ama `unmerged` görünen eski branch'ler oluştu. Tek standart uygulanır:

| Hedef | Strateji | Açıklama |
|---|---|---|
| `feat/*`, `fix/*`, `chore/*` → **`develop`** | **Squash and merge** | Her PR `develop`'a tek, temiz bir Conventional Commit olarak girer. |
| **`develop`** → **`main`** (Release) | **Create a merge commit** | Release geçmişi korunur ve üzerine `vX.Y.Z` SemVer tag'i basılır. |

- ❌ Bir PR `Squash` ile birleştirildiyse, kaynak branch'te kalan eski commit'leri tekrar başka bir branch'e veya `develop`'a merge etme — **hemen sil**.
- ❌ Feature branch'ine `develop`'ı tekrar tekrar merge edip ardından `develop`'a merge commit atma. Güncelleme gerekiyorsa `git fetch origin && git merge origin/develop` sonrası PR'ı **Squash and merge** ile kapat.

---

## 4. Merge Sonrası Zorunlu Branch Temizliği

Tamamlanmış hiçbir `feat/*` veya `fix/*` branch'i repo üzerinde açık bırakılmaz:
1. GitHub ayarlarından **"Automatically delete head branches"** açık tutulur; PR merge edildiği anda remote branch otomatik silinir.
2. Her geliştirici PR merge edildikten sonra yerelinde şu temizliği çalıştırır:
   ```bash
   git checkout develop
   git pull --ff-only origin develop
   git fetch origin --prune
   git branch -d <tamamlanan-branch>
   ```

---

## 5. Commit Mesajı Standardı (Conventional Commits)

Format: `<tip>(<kapsam>): <kısa İngilizce veya Türkçe özet>`

- **Tipler:** `feat`, `fix`, `chore`, `docs`, `test`, `refactor`, `ci`, `build`
- **Kapsamlar:** `backend`, `mobile`, `admin-web`, `rag`, `doc-generator`, `academic-calendar`, `rules-engine`, `transcript-hmac`, `assets`, `ops`
- **Örnekler:**
  - `feat(academic-calendar): add public academic periods and calendar days endpoints`
  - `fix(mobile): wire feature screens in AppShell`
  - `docs(git): add team git workflow and branch rules`

---

## 6. Kesin Yasaklar ve Güvenlik (PII / Çöp Dosya Kontrolü)

Commit öncesi **`git status` ve `git diff --staged` kontrolü zorunludur.** Şunlar ASLA commit edilmez:
- Gerçek öğrenci transkriptleri, T.C. kimlik numaraları, gerçek öğrenci adı/numarası/telefonu/e-postası (şablonlarda yalnızca `{{placeholder}}` kullanılır).
- `.env`, API anahtarları, HMAC secret'ları, JWT secret'ları, veritabanı dosyaları (`*.db`, `storage/`).
- Yerelde üretilen build/platform çıktıları (`mobile/build/`, `.dart_tool/`, `node_modules/`, `__pycache__/`, `coverage/`).
- `git add .` veya `git add -A` körü körüne kullanılmaz; yalnızca ilgili dosyalar eklenir.

---

## 7. AI Kodlama Asistanları İçin Zorunlu Kurallar

Ekip üyelerinden biri Cursor / Antigravity / Claude / Gemini ile çalışırken AI asistanına şu kurallar geçerlidir:
1. Yeni iş için branch açmadan önce `git checkout develop && git pull --ff-only origin develop` çalıştır.
2. Asla `main` veya `develop` üzerine doğrudan commit/push atma.
3. Asla `git push --force` veya ortak branch'lerde `git reset --hard` kullanma.
4. `git add .` yerine dosya yollarını tek tek belirterek stage et; commit öncesi PII/secret taraması yap.
5. İş bitip PR oluşturulduktan sonra merge işlemini ve `develop` güncellemesini kullanıcıya bildir; eski branch'i silmeyi unutma.

---

## 8. GitHub Repository Governance Ayarları (Repo Sahibi Checklist)

`mehmeteaydin/internship-mobilapp` → **Settings → Branches / General**:
- [ ] **Default branch:** `main` (veya aktif geliştirme akışına göre korunmuş `develop` + `main`).
- [ ] **General → Pull Requests:**
  - `Allow squash merging` ✅ (Feature/Fix PR'ları için)
  - `Allow merge commits` ✅ (Yalnızca `develop` → `main` release PR'ları için)
  - `Automatically delete head branches` ✅ (Zorunlu!)
- [ ] **Branch Protection (`main`):**
  - Require a pull request before merging ✅ (Min 1 approval)
  - Do not allow bypassing the above settings ✅
  - Block force pushes ✅
  - Restrict deletions ✅
- [ ] **Branch Protection (`develop`):**
  - Require a pull request before merging ✅ (Min 1 approval)
  - Require status checks to pass (`pytest`, `vitest`, `flutter test`) ✅
  - Block force pushes ✅
  - Restrict deletions ✅

---

## 9. Günlük Kullanım Özeti (Kopyala-Yapıştır)

```bash
# 1. Yeni işe başlarken (HER ZAMAN güncel develop'tan!)
git checkout develop
git pull --ff-only origin develop
git checkout -b feat/<isim>-<konu>

# 2. Değişiklikleri kontrol edip commit atarken
git status -s
git diff
git add <ilgili-dosya-1> <ilgili-dosya-2>
git commit -m "feat(<kapsam>): <kisa-ozet>"
git push -u origin feat/<isim>-<konu>

# 3. GitHub'da PR aç -> Review al -> "Squash and merge" ile birleştir (head branch otomatik silinsin)

# 4. Yereli temizlerken
git checkout develop
git pull --ff-only origin develop
git fetch origin --prune
git branch -d feat/<isim>-<konu>
```
