#!/usr/bin/env bash
set -euo pipefail

# Staj Yardimcisi Backend Tek Komutla Kurulum ve Calistirma Betigi
# Ilk kez calisan bir sistemde Python surumu, sanal ortam, paketler, .env,
# veritabani erisimi, Alembic migration ve baslangic seed adimlarini otomatik yapar.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

MODE="local"          # local | docker | test | setup-only
DB_POLICY="auto"      # auto | sqlite | strict-pg
INSTALL_SYS_DEPS="no"
RELOAD_FLAG="--reload"
PORT="${PORT:-8000}"

info()  { printf '\033[1;34m[run.sh]\033[0m %s\n' "$*"; }
warn()  { printf '\033[1;33m[run.sh UYARI]\033[0m %s\n' "$*" >&2; }
error() { printf '\033[1;31m[run.sh HATA]\033[0m %s\n' "$*" >&2; }

usage() {
  cat <<'EOF'
Staj Yardimcisi Backend Baslatici

Kullanim:
  ./run.sh [secenekler]

Secenekler:
  (varsayilan)           Sistem/paket kontrolu -> .venv & pip kurulum -> .env -> migration -> seed -> Uvicorn
  --sqlite               PostgreSQL kontrolu olmadan dogrudan yerel SQLite (storage/dev.db) ile baslat
  --strict-pg            PostgreSQL erisilemiyorsa SQLite'a dusmek yerine hata ver
  --docker               Docker Compose yiginini (postgres, api, rag-worker, admin-web) baslat
  --test                 Gelistirme/test bagimliliklarini kontrol et ve pytest paketini calistir
  --setup-only           Kurulum, migration ve seed adimlarini yap, sunucuyu baslatmadan cik
  --install-system-deps  Eksik LibreOffice/font sistem paketlerini paket yoneticisiyle kurmayi dene (sudo gerekebilir)
  --no-reload            Uvicorn dosya izleme (--reload) ozelligini kapat
  --port <PORT>          Dinlenecek HTTP portu (varsayilan: 8000)
  -h, --help             Bu yardimi goster
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --sqlite)
      DB_POLICY="sqlite"
      shift
      ;;
    --strict-pg)
      DB_POLICY="strict-pg"
      shift
      ;;
    --docker)
      MODE="docker"
      shift
      ;;
    --test)
      MODE="test"
      shift
      ;;
    --setup-only)
      MODE="setup-only"
      shift
      ;;
    --install-system-deps)
      INSTALL_SYS_DEPS="yes"
      shift
      ;;
    --no-reload)
      RELOAD_FLAG=""
      shift
      ;;
    --port)
      if [[ $# -lt 2 ]]; then
        error "--port secenegi bir sayi degeri bekler."
        exit 1
      fi
      PORT="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      error "Bilinmeyen secenek: $1"
      usage >&2
      exit 1
      ;;
  esac
done

install_system_packages_if_requested() {
  if [[ "$INSTALL_SYS_DEPS" != "yes" ]]; then
    return 0
  fi
  local prefix=""
  if [[ "$(id -u)" -ne 0 ]]; then
    if command -v sudo >/dev/null 2>&1; then
      prefix="sudo"
    else
      warn "Sistem paketleri icin root/sudo bulunamadi; sistem paketi kurulumu atlandi."
      return 0
    fi
  fi

  if command -v apt-get >/dev/null 2>&1; then
    info "apt-get ile libreoffice-writer-nogui, fonts-liberation ve python3-venv kuruluyor..."
    $prefix apt-get update && $prefix apt-get install -y libreoffice-writer-nogui fonts-liberation python3-venv python3-pip
  elif command -v dnf >/dev/null 2>&1; then
    info "dnf ile libreoffice-writer ve liberation-serif-fonts kuruluyor..."
    $prefix dnf install -y libreoffice-writer liberation-serif-fonts
  elif command -v pacman >/dev/null 2>&1; then
    info "pacman ile libreoffice-fresh ve ttf-liberation kuruluyor..."
    $prefix pacman -Sy --noconfirm libreoffice-fresh ttf-liberation
  else
    warn "Desteklenen paket yoneticisi (apt-get/dnf/pacman) bulunamadi."
  fi
}

find_python_bin() {
  local cand
  for cand in python3.12 python3.11 python3; do
    if command -v "$cand" >/dev/null 2>&1; then
      if "$cand" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>/dev/null; then
        printf '%s' "$cand"
        return 0
      fi
    fi
  done
  return 1
}

ensure_env_file() {
  if [[ -f ".env" ]]; then
    return 0
  fi
  if [[ ! -f ".env.example" ]]; then
    error ".env.example bulunamadi!"
    exit 1
  fi
  info ".env dosyasi olusturuluyor (.env.example kopyalaniyor ve guvenli anahtarlar uretiliyor)..."
  cp .env.example .env

  local py_tool
  py_tool="$(command -v python3 || command -v python)"
  if [[ -n "$py_tool" ]]; then
    "$py_tool" - <<'PY'
import secrets
from pathlib import Path

env_path = Path(".env")
text = env_path.read_text(encoding="utf-8")
text = text.replace(
    "change_me_min_32_bytes_admin_jwt_secret",
    secrets.token_hex(24),
)
text = text.replace(
    "change_me_min_32_bytes_hmac_secret",
    secrets.token_hex(24),
)
env_path.write_text(text, encoding="utf-8")
PY
  fi
}

check_system_dependencies() {
  install_system_packages_if_requested

  if ! command -v libreoffice >/dev/null 2>&1 && ! command -v soffice >/dev/null 2>&1; then
    warn "LibreOffice bulunamadi. DOCX ve native kontrol formu PDF uretimi calisir ancak .docx -> PDF donusumu icin LibreOffice gereklidir."
    warn "Kurulum ornegi (Ubuntu/Debian): sudo apt-get install -y libreoffice-writer-nogui fonts-liberation  (veya ./run.sh --install-system-deps)"
  else
    info "LibreOffice hazir: $(libreoffice --version 2>/dev/null || soffice --version 2>/dev/null || echo 'ok')"
  fi
}

ensure_python_venv_and_deps() {
  local need_dev="${1:-no}"
  local py_sys
  if ! py_sys="$(find_python_bin)"; then
    error "Python 3.11 veya ustu bulunamadi. Lutfen Python 3.11+ kurun (veya uv yukleyin)."
    exit 1
  fi
  info "Sistem Python: $($py_sys --version)"

  if [[ ! -x ".venv/bin/python" ]]; then
    info "Sanal ortam (.venv) olusturuluyor..."
    if command -v uv >/dev/null 2>&1; then
      uv venv --python "$py_sys" .venv
    else
      if ! "$py_sys" -c "import venv" 2>/dev/null; then
        error "Python 'venv' modulu eksik. Debian/Ubuntu'da: sudo apt-get install -y python3-venv"
        exit 1
      fi
      "$py_sys" -m venv .venv
    fi
  fi

  local venv_py=".venv/bin/python"
  local hash_tool
  hash_tool="$(command -v sha256sum || command -v shasum)"
  local expected_hash
  expected_hash="$("$venv_py" -c "
import hashlib
from pathlib import Path
h = hashlib.sha256()
for fname in ('requirements.txt', 'requirements-dev.txt'):
    p = Path(fname)
    if p.exists():
        h.update(p.read_bytes())
h.update(b'dev=' + b'$need_dev')
print(h.hexdigest())
")"

  local stamp_file=".venv/.deps_hash"
  local current_hash=""
  if [[ -f "$stamp_file" ]]; then
    current_hash="$(cat "$stamp_file" 2>/dev/null || true)"
  fi

  local imports_ok="yes"
  local check_modules="fastapi,uvicorn,sqlalchemy,alembic,pymupdf,docx,asyncpg,aiosqlite,pydantic_settings,jwt,httpx"
  if [[ "$need_dev" == "yes" ]]; then
    check_modules="${check_modules},pytest,pytest_asyncio"
  fi
  if ! "$venv_py" -c "
for mod in '${check_modules}'.split(','):
    __import__(mod)
" 2>/dev/null; then
    imports_ok="no"
  fi

  if [[ "$current_hash" != "$expected_hash" || "$imports_ok" == "no" ]]; then
    info "Python paketleri kontrol ediliyor / kuruluyor..."
    local req_file="requirements.txt"
    if [[ "$need_dev" == "yes" ]]; then
      req_file="requirements-dev.txt"
    fi
    if command -v uv >/dev/null 2>&1; then
      uv pip install --python "$venv_py" -r "$req_file"
      if [[ "$need_dev" != "yes" ]]; then
        uv pip install --python "$venv_py" "aiosqlite>=0.20.0"
      fi
    else
      "$venv_py" -m pip install --upgrade pip
      "$venv_py" -m pip install -r "$req_file"
      if [[ "$need_dev" != "yes" ]]; then
        "$venv_py" -m pip install "aiosqlite>=0.20.0"
      fi
    fi

    # Post-install verification
    "$venv_py" -c "
for mod in '${check_modules}'.split(','):
    __import__(mod)
"
    printf '%s' "$expected_hash" > "$stamp_file"
    info "Tum Python paketleri basariyla dogrulandi."
  else
    info "Python paketleri zaten guncel."
  fi
}

load_env_preserving_overrides() {
  # Preserve explicitly exported env variables over .env defaults
  .venv/bin/python - <<'PY' > .venv/.env.exports
from pathlib import Path
import os, shlex

env_path = Path(".env")
if not env_path.exists():
    raise SystemExit(0)

for raw_line in env_path.read_text(encoding="utf-8").splitlines():
    line = raw_line.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    key, val = line.split("=", 1)
    key = key.strip()
    val = val.strip()
    if (len(val) >= 2) and ((val[0] == val[-1] == '"') or (val[0] == val[-1] == "'")):
        val = val[1:-1]
    if key and key not in os.environ:
        print(f"export {key}={shlex.quote(val)}")
PY
  # shellcheck disable=SC1091
  source .venv/.env.exports
  rm -f .venv/.env.exports
}

resolve_database_and_dirs() {
  mkdir -p storage/templates
  local tmp_target="${TMPFS_DIR:-/tmp/staj_docs}"
  if ! mkdir -p "$tmp_target" 2>/dev/null || [[ ! -w "$tmp_target" ]]; then
    tmp_target="${SCRIPT_DIR}/storage/tmp_docs"
    mkdir -p "$tmp_target"
    export TMPFS_DIR="$tmp_target"
  fi
  if [[ -z "${TEMPLATES_STORAGE_DIR:-}" ]]; then
    export TEMPLATES_STORAGE_DIR="${SCRIPT_DIR}/storage/templates"
  fi

  local db_url="${DATABASE_URL:-}"
  if [[ "$DB_POLICY" == "sqlite" ]]; then
    export DATABASE_URL="sqlite+aiosqlite:///./storage/dev.db"
    info "Veritabani (--sqlite): ${DATABASE_URL}"
    return 0
  fi

  if [[ -z "$db_url" ]]; then
    export DATABASE_URL="sqlite+aiosqlite:///./storage/dev.db"
    info "DATABASE_URL tanimsiz, yerel SQLite kullaniliyor: ${DATABASE_URL}"
    return 0
  fi

  if [[ "$db_url" == postgresql* ]]; then
    local pg_reachable
    pg_reachable="$(.venv/bin/python - <<'PY' "$db_url"
import socket, sys
from urllib.parse import urlparse

raw = sys.argv[1].replace("postgresql+asyncpg://", "postgresql://").replace("postgresql+psycopg://", "postgresql://")
u = urlparse(raw)
host = u.hostname or "localhost"
port = u.port or 5432
try:
    with socket.create_connection((host, port), timeout=1.5):
        print("yes")
except OSError:
    print(f"no:{host}:{port}")
PY
)"
    if [[ "$pg_reachable" == "yes" ]]; then
      info "PostgreSQL baglantisi hazir (${db_url%%@*}@...)."
    else
      local host_port="${pg_reachable#no:}"
      if [[ "$DB_POLICY" == "strict-pg" ]]; then
        error "PostgreSQL (${host_port}) erisilemez durumda (--strict-pg etkin)."
        error "PostgreSQL baslatin veya ./run.sh --docker / ./run.sh --sqlite kullanin."
        exit 1
      fi
      warn "PostgreSQL (${host_port}) su anda ulasilabilir degil; gelistirme icin yerel SQLite'a geciliyor (storage/dev.db)."
      export DATABASE_URL="sqlite+aiosqlite:///./storage/dev.db"
    fi
  fi
}

run_docker_mode() {
  if ! command -v docker >/dev/null 2>&1; then
    error "'docker' komutu bulunamadi."
    exit 1
  fi
  if ! docker compose version >/dev/null 2>&1; then
    error "'docker compose' eklentisi bulunamadi."
    exit 1
  fi
  ensure_env_file
  info "Docker Compose yigini baslatiliyor..."
  docker compose up --build
}

main() {
  if [[ "$MODE" == "docker" ]]; then
    run_docker_mode
    exit 0
  fi

  check_system_dependencies

  if [[ "$MODE" == "test" ]]; then
    ensure_python_venv_and_deps "yes"
    info "Tum pytest test paketi calistiriliyor..."
    exec .venv/bin/pytest -c pyproject.toml tests -v
  fi

  ensure_python_venv_and_deps "no"
  ensure_env_file
  load_env_preserving_overrides
  resolve_database_and_dirs

  info "Alembic veritabani migration'lari uygulaniyor (alembic upgrade head)..."
  .venv/bin/alembic upgrade head

  info "Baslangic verileri yukleniyor (seed_dev_data.py)..."
  .venv/bin/python scripts/seed_dev_data.py

  if [[ "$MODE" == "setup-only" ]]; then
    info "Kurulum, migration ve seed islemleri basariyla tamamlandi (--setup-only)."
    exit 0
  fi

  info "================================================================"
  info "Staj Yardimcisi API baslatiliyor..."
  info "  Saglik kontrolu : http://127.0.0.1:${PORT}/health"
  info "  Swagger / Docs  : http://127.0.0.1:${PORT}/docs"
  info "  OpenAPI JSON    : http://127.0.0.1:${PORT}/openapi.json"
  info "================================================================"

  # shellcheck disable=SC2086
  exec .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port "$PORT" $RELOAD_FLAG
}

main "$@"
