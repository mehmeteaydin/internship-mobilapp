# Staj Yardımcısı — Backend API (`backend/`)

Erciyes Üniversitesi Yazılım Mühendisliği Staj Uygulama İlkeleri (v3.1) ile uyumlu; **Zero-Retention** transkript analizi, deterministik kural motoru, stateless HS256 HMAC belge yetkilendirmesi, akademik takvim iş günü hesabı, DOCX/`tmpfs`-PDF/native-PDF belge üretimi ve RAG bilgi asistanı servislerini sunan FastAPI backend'idir.

---

## 1. Tek Komutla Hızlı Başlangıç (`./run.sh`)

İlk defa kurulan bir Linux/macOS sistemde bağımlılıkları kontrol edip backend'i ayağa kaldırmak için:

```bash
cd backend
chmod +x run.sh
./run.sh
```

`./run.sh` sırasıyla şu adımları otomatik uygular:
1. Python `3.11+` ve sistem araçlarını (`libreoffice` / font durumu) kontrol eder.
2. `.venv` yoksa oluşturur; `requirements.txt` (+ yerel SQLite sürücüsü) paketlerini `uv` veya `pip` ile kurar ve import doğrulaması yapar.
3. `.env` yoksa `.env.example` dosyasından kopyalar ve `ADMIN_JWT_SECRET` / `HMAC_KEYS_JSON` için güçlü rastgele anahtarlar üretir.
4. `DATABASE_URL` içindeki PostgreSQL erişilebilirse PostgreSQL kullanır; erişilemezse yerelde sorunsuz ayağa kalkmak için otomatik `sqlite+aiosqlite:///./storage/dev.db` moduna düşer.
5. `alembic upgrade head` ile tüm veritabanı tablolarını kurar.
6. `scripts/seed_dev_data.py` ile idempotent başlangıç verilerini (ilk yönetici, yayındaki `v3.1.0` kural seti, `YZ 108`/`YZ 310` dahil ders eşanlamlıları, akademik dönemler, resmî tatiller ve aktif başvuru şablonu) yükler.
7. Sunucuyu başlatır:
   - **Health:** `http://127.0.0.1:8000/health`
   - **Swagger UI:** `http://127.0.0.1:8000/docs`
   - **OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json`

### Diğer Çalıştırma Modları

| Komut | Açıklama |
|---|---|
| `./run.sh --sqlite` | PostgreSQL aramadan doğrudan yerel SQLite (`storage/dev.db`) ile çalıştırır |
| `./run.sh --strict-pg` | PostgreSQL'e bağlanamazsa fallback yapmadan hata verir (production benzeri kontrol) |
| `./run.sh --docker` | `postgres` (`pgvector/pgvector:pg16`), `api`, `rag-worker` ve `admin-web` konteynerlerini ayağa kaldırır |
| `./run.sh --test` | Test bağımlılıklarını kontrol edip tüm `pytest` paketini çalıştırır |
| `./run.sh --setup-only` | Sanal ortam, paket kurulumu, migration ve seed işlemlerini yapıp sunucuyu başlatmadan çıkar |
| `./run.sh --install-system-deps` | Eksik `libreoffice-writer-nogui` / `fonts-liberation` paketlerini sistem paket yöneticisiyle kurmayı dener |
| `./run.sh --port 8080 --no-reload` | Özel portta reload kapalı çalıştırır |

---

## 2. Sistem Gereksinimleri & Ortam Değişkenleri

- **Python:** `3.11+` (önerilen: `3.12`)
- **PDF Dönüşümü (`.docx` → `.pdf`):** `libreoffice` (`libreoffice-writer-nogui` + `fonts-liberation`). *Not:* Orijinal PDF kontrol formu overlay (`erciyes_control_form`) ve `.docx` üretimi LibreOffice olmadan da RAM içinde çalışır.
- **Üretim Veritabanı:** PostgreSQL 16 + `pgvector` eklentisi ([docker-compose.yml](docker-compose.yml)).

Önemli `.env` değişkenleri ([.env.example](.env.example)):
- `DATABASE_URL`: Async SQLAlchemy URL'si (`postgresql+asyncpg://...` veya `sqlite+aiosqlite:///...`).
- `ADMIN_JWT_SECRET`: Admin access JWT imzalama anahtarı (en az 32 byte).
- `HMAC_ACTIVE_KID` / `HMAC_KEYS_JSON`: Öğrenci `transcript_analysis_token` ve `document_authorization_token` imzalama anahtarları (`kid` rotasyonu destekli).
- `TMPFS_DIR`: LibreOffice PDF dönüşümü için RAM tabanlı geçici dizin (`docker-compose.yml` üzerinde `tmpfs: /tmp/staj_docs`).
- `TEMPLATES_STORAGE_DIR`: Admin tarafından yüklenen şablonların saklandığı kalıcı dizin.
- `TRUSTED_PROXY_IPS`: CIDR destekli güvenilir reverse proxy IP/ağ listesi (ör. `172.16.0.0/12,10.0.0.0/8,127.0.0.1/32`). `X-Forwarded-For` başlığı yalnızca güvenilir proxy'den geldiğinde **sağdan sola** taranır; böylece soldaki sahte IP'lerle limit atlatılamaz.
- **Ayrılmış İstek Sınırları (dk başına):** Öğrenci trafiğinin admin oturumunu kilitlememesi ve üniversite kampüs NAT ağı (tek çıkış IP'si altında eşzamanlı çok sayıda öğrenci) nedeniyle sınırlar 4 ayrı kovada tutulur:
  - `RATE_LIMIT_PUBLIC_GET_REQUESTS_PER_MINUTE` (varsayılan `300`): herkese açık okuma (`GET`/`HEAD`)
  - `RATE_LIMIT_REQUESTS_PER_MINUTE` (varsayılan `60`): pahalı `POST` uçları (transkript analizi, belge üretimi, asistan)
  - `ADMIN_RATE_LIMIT_REQUESTS_PER_MINUTE` (varsayılan `120`): `/api/v1/admin/*` uçları (giriş hariç)
  - `LOGIN_RATE_LIMIT_REQUESTS_PER_MINUTE` (varsayılan `10`): `POST /api/v1/admin/auth/login`

---

## 3. Veritabanı Yönetimi, Seed ve Yedekleme

### Geliştirme Seed Varsayılanları (`scripts/seed_dev_data.py`)
`./run.sh` otomatik olarak çalıştırır (idempotenttir). İsteğe bağlı ortam değişkenleriyle özelleştirilebilir:
- `SEED_ADMIN_EMAIL` (varsayılan: `komisyon.admin@univ.edu.tr`)
- `SEED_ADMIN_PASSWORD` (varsayılan: `Admin12345!`)

İlk yöneticiyi tek başına oluşturmak için CLI (`bootstrap.py` yalnızca ortam değişkenlerini okur):
```bash
BOOTSTRAP_ADMIN_EMAIL=komisyon.admin@erciyes.edu.tr \
BOOTSTRAP_ADMIN_PASSWORD='StrongPassword123!' \
.venv/bin/python -m app.modules.admin_auth.bootstrap
```

### Üretim (Production) Kurulumu (`docker-compose.prod.yml`)
1. `.env.prod` dosyasını hazırlayın (`POSTGRES_PASSWORD`, `DATABASE_URL`, `ADMIN_JWT_SECRET` ≥ 32 byte, `HMAC_ACTIVE_KID`, `HMAC_KEYS_JSON` ≥ 32 byte, `CORS_ORIGINS`, `TRUSTED_PROXY_IPS`). `APP_ENV=production` iken varsayılan `change_me*` anahtarlar reddedilir.
2. TLS sertifikalarını `backend/deploy/certs/fullchain.pem` ve `backend/deploy/certs/privkey.pem` yoluna koyun (veya `TLS_CERTS_DIR` ile başka dizin belirtin). `nginx.conf` 80 → 443 HTTPS yönlendirmesi yapar ve CSP dâhil güvenlik başlıklarını ekler. TLS dış bir yük dengeleyici/ingress üzerinde sonlandırılacaksa `nginx.conf` içinde yalnızca iç HTTP dinlenecek şekilde uyarlayın.
3. Yığını başlatın (`migrate` servisi `alembic upgrade head` çalıştırdıktan sonra `api` ve `rag-worker` açılır):
   ```bash
   docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
   ```
4. İlk yöneticiyi oluşturun:
   ```bash
   docker compose -f docker-compose.prod.yml --env-file .env.prod exec \
     -e BOOTSTRAP_ADMIN_EMAIL=komisyon.admin@erciyes.edu.tr \
     -e BOOTSTRAP_ADMIN_PASSWORD='StrongPassword123!' \
     api python -m app.modules.admin_auth.bootstrap
   ```
5. `scripts/seed_dev_data.py` güvenlik gereği `APP_ENV=production` iken **çalışmaz** (hata verip çıkar). Üretimde ilk girişten sonra **Admin Paneli** üzerinden şu sırayla gerçek verileri tanımlayın:
   - Akademik dönemler ve tatil günleri (`academic_periods`, `calendar_days`)
   - Ders takma adları (`course_aliases`) ve onaylı kural seti (`rule_sets` → yayınla)
   - Resmî başvuru/kontrol şablonları (`document_templates` → yükle ve aktive et)
   - Doğrulanmış Erciyes RAG kaynakları (`rag_sources` → reindex başlat)

### Yedekleme ve Geri Yükleme Testi (`scripts/backup_restore_db.sh`)
```bash
./scripts/backup_restore_db.sh backup ./backups
./scripts/backup_restore_db.sh verify ./backups/staj_yardimcisi_YYYYMMDD_HHMMSSZ.dump
CONFIRM_RESTORE=yes ./scripts/backup_restore_db.sh restore ./backups/staj_yardimcisi_YYYYMMDD_HHMMSSZ.dump
```

Geri yükleme sonrası satır sayısı doğrulaması için örnek kontrol sorgusu (`rule_sets`, `document_templates`, `rag_sources`, `rag_documents`, `calendar_days`):
```bash
psql "$DATABASE_URL" -c "
  SELECT 'rule_sets' AS tbl, COUNT(*) FROM rule_sets
  UNION ALL SELECT 'document_templates', COUNT(*) FROM document_templates
  UNION ALL SELECT 'rag_sources', COUNT(*) FROM rag_sources
  UNION ALL SELECT 'rag_documents', COUNT(*) FROM rag_documents
  UNION ALL SELECT 'calendar_days', COUNT(*) FROM calendar_days;"
```
> *Not (2026-12-29):* Yerel geliştirme ortamında Docker daemon ve `pg_dump`/`pg_restore`/`psql` araçları çalışmadığı için canlı PostgreSQL geri yükleme tatbikatı bu makinede çalıştırılamadı; PostgreSQL/Docker erişimi olan sunucuda veya CI ortamında yukarıdaki komutlarla doğrulayıp çıktıyı bu bölüme ekleyin.

### Bağımlılık Kilidi ve Kod Kalitesi Araçları
- `requirements.lock`: `requirements.txt` içindeki çalışma zamanı paketlerinin sabitlenmiş (pinned) sürümlerini içerir.
- `ruff` ve `mypy` ayarları [pyproject.toml](pyproject.toml) içinde tanımlıdır (`requirements-dev.txt` üzerinden kurulur):
  ```bash
  ruff check app scripts tests
  mypy app
  ```

---

## 4. Mimari ve Modül Haritası

| Dizin | Sorumluluk |
|---|---|
| `app/core/` | Ayarlar (`config.py`), async DB (`database.py`), standart hata zarfı (`errors.py`), PII maskeli JSON log (`logging.py`), sliding-window rate limit (`rate_limit.py`), HS256 zero-PII HMAC jetonları (`hmac_tokens.py`) |
| `app/modules/admin_auth/` | `scrypt` parola hash, JWT + `HttpOnly` refresh rotasyonu, çalınmış token aile iptali (`family_id`), CSRF `Origin` kontrolü, `audit_logs` |
| `app/modules/rules_engine/` | v3.1 deterministik uygunluk motoru (İSG-1/İSG-2, 5+ dinamik yıl, `ET`/`MU`/`DC`/`DD` kuralları, `period_overrides`), simülasyon/diff, React Flow/Mermaid derleyici, taslak/publish/rollback, `course_aliases` |
| `app/modules/transcript_parser/` | RAM içi e-Devlet + çift sütunlu OBİSİS (TR/ENG) PDF ayrıştırıcı (`Hazırlık` yıl ayrımı, `YZ 108`/`YZ 310`), sunucu taraflı diff |
| `app/modules/academic_calendar/` | `5_DAYS`/`6_DAYS` iş günü hesabı, tam/yarım gün resmî tatil, 10 gün önceden başvuru uyarısı, dönem/takvim admin CRUD |
| `app/modules/doc_generator/` | `.docx` (paragraf, tablo, TextBox, header/footer) + `tmpfs` PDF + orijinal kontrol formu native PDF overlay (`erciyes_control_form`), atomik şablon aktivasyonu & soft archive |
| `app/modules/rag_assistant/` | Kaynak öncelikli RAG asistanı (`pgvector`) ve kalıcı `FOR UPDATE SKIP LOCKED` reindex worker |

---

## 5. Mobil (Flutter) & Admin Web Entegrasyon Özeti

### Öğrenci Akışı (Anonim — Sıfır Öğrenci Login)
1. `POST /api/v1/transcript/analyze` (multipart `file` $\le 5\text{ MB}$ dijital PDF) → `parser_snapshot` + 15 dk `transcript_analysis_token`.
2. `POST /api/v1/eligibility/evaluate` (`parser_snapshot` + `confirmed_snapshot` + `transcript_analysis_token` + `student_confirmed`) → Yalnızca kesin `ELIGIBLE` + `student_confirmed=true` + sunucu diff `student_declared=false` ise 10 dk `document_authorization_token` döner.
3. `GET /api/v1/rules/active` ve `GET /api/v1/rules/active/flowchart` → Aktif kurallar ve akış diyagramı.
4. `POST /api/v1/documents/calculate-dates` → Tatil düşümlü kapsayıcı bitiş tarihi + 10 gün/pencere uyarıları.
5. `POST /api/v1/documents/generate` (`document_authorization_token` gövde veya `X-Document-Authorization` başlığında) → İndirilebilir `.docx` veya `.pdf` (`Cache-Control: no-store`).
   - Desteklenen `template_key` değerleri: `internship_application_form` (varsayılan), `erciyes_mandatory_internship_form` (Erciyes Zorunlu Staj Formu), `erciyes_control_form` (Erciyes Staj Başvuru Kontrol Formu).
6. `POST /api/v1/assistant/ask` → Yönerge/SSS RAG yanıtı.

### Kritik Hata Zarfı (`ErrorEnvelope`)
Tüm hatalar `{ "code": "...", "message": "...", "details": {...}, "request_id": "..." }` formatında döner:
- `401 DOCUMENT_AUTHORIZATION_INVALID` / `TRANSCRIPT_TOKEN_INVALID`
- `403 DOCUMENT_NOT_AUTHORIZED` / `PERIOD_NOT_AUTHORIZED`
- `409 RULE_VERSION_CHANGED` / `ACTIVE_TEMPLATE_CANNOT_ARCHIVE`
- `413 FILE_TOO_LARGE` (`> 5 MB`)
- `415 PDF_NO_TEXT_LAYER` / `INVALID_PDF_FILE` / `INVALID_DOCX_TEMPLATE`
- `422 TEMPLATE_PLACEHOLDERS_INVALID` / `TEMPLATE_FORMAT_UNSUPPORTED`

---

## 6. Güvenlik ve Zero-Retention İlkeleri
- Öğrenci transkriptleri ve üretilen başvuru belgeleri **asla** diske, veritabanına veya loglara kaydedilmez; LibreOffice PDF dönüşümü izole geçici alt klasörlerde çalışıp `finally:` bloğunda silinir.
- İstemcinin gönderdiği `eligible`, `verified`, `student_declared` veya sahte `rule_version` alanları tamamen yok sayılır.
- HMAC imzaları yalnızca `HS256` allow-list ve sabit-zamanlı `hmac.compare_digest` ile doğrulanır.
