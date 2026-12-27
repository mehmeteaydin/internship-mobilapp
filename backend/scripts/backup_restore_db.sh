#!/usr/bin/env bash
set -euo pipefail

# PostgreSQL pg_dump / pg_restore & verification script for Staj Yardımcısı.
# Usage:
#   ./backup_restore_db.sh backup [output_dir]
#   CONFIRM_RESTORE=yes ./backup_restore_db.sh restore <dump_file> [target_db_url]
#   ./backup_restore_db.sh verify <dump_file>

SCRIPT_NAME="$(basename "$0")"
DEFAULT_DB_URL="${DATABASE_URL:-postgresql://postgres:postgres@localhost:5432/staj_yardimcisi}"

EXPECTED_TABLES=(
  admin_users
  admin_refresh_sessions
  audit_logs
  rule_sets
  course_aliases
  academic_periods
  calendar_days
  document_templates
  rag_sources
  rag_documents
  rag_reindex_jobs
)

normalize_pg_url() {
  local raw="$1"
  raw="${raw/postgresql+asyncpg:\/\//postgresql://}"
  raw="${raw/postgresql+psycopg:\/\//postgresql://}"
  printf '%s' "$raw"
}

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "[$SCRIPT_NAME] ERROR: '$1' command not found in PATH." >&2
    exit 1
  fi
}

compute_sha256() {
  local file_path="$1"
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$file_path"
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$file_path"
  else
    echo "[$SCRIPT_NAME] ERROR: sha256sum or shasum is required." >&2
    exit 1
  fi
}

verify_sidecar_checksum() {
  local dump_file="$1"
  local checksum_file="${dump_file}.sha256"
  if [[ -f "$checksum_file" ]]; then
    local expected actual
    expected="$(awk '{print $1}' "$checksum_file")"
    actual="$(compute_sha256 "$dump_file" | awk '{print $1}')"
    if [[ "$expected" != "$actual" ]]; then
      echo "[$SCRIPT_NAME] ERROR: Checksum mismatch for '$dump_file'!" >&2
      exit 1
    fi
    echo "[$SCRIPT_NAME] Checksum verified: $actual"
  fi
}

usage() {
  cat <<EOF
Staj Yardımcısı PostgreSQL Backup & Restore Utility

Commands:
  backup [output_dir]                 Dump database in custom pg_dump format + .sha256 sidecar
  restore <dump_file> [db_url]        Restore dump into target DB (requires CONFIRM_RESTORE=yes)
  verify <dump_file>                  Restore into a temporary DB, verify core/RAG tables, and drop temp DB
  --help                              Show this message

Environment:
  DATABASE_URL      SQLAlchemy or libpq PostgreSQL URL (default: localhost staj_yardimcisi)
  CONFIRM_RESTORE   Must be set to 'yes' to run restore
EOF
}

cmd_backup() {
  local out_dir="${1:-./backups}"
  require_cmd pg_dump
  mkdir -p "$out_dir"

  local pg_url timestamp dump_file
  pg_url="$(normalize_pg_url "$DEFAULT_DB_URL")"
  timestamp="$(date -u +%Y%m%d_%H%M%SZ)"
  dump_file="${out_dir%/}/staj_yardimcisi_${timestamp}.dump"

  pg_dump \
    --format=custom \
    --no-owner \
    --no-privileges \
    --dbname="$pg_url" \
    --file="$dump_file"

  compute_sha256 "$dump_file" > "${dump_file}.sha256"
  echo "[$SCRIPT_NAME] Backup created: $dump_file"
  echo "[$SCRIPT_NAME] Checksum file: ${dump_file}.sha256"
}

cmd_restore() {
  local dump_file="${1:-}"
  local target_url_raw="${2:-$DEFAULT_DB_URL}"
  if [[ -z "$dump_file" || ! -f "$dump_file" ]]; then
    echo "[$SCRIPT_NAME] ERROR: Dump file not found: '$dump_file'" >&2
    exit 1
  fi
  if [[ "${CONFIRM_RESTORE:-}" != "yes" ]]; then
    echo "[$SCRIPT_NAME] ERROR: Set CONFIRM_RESTORE=yes to confirm database restore." >&2
    exit 1
  fi

  require_cmd pg_restore
  verify_sidecar_checksum "$dump_file"

  local target_url
  target_url="$(normalize_pg_url "$target_url_raw")"
  pg_restore \
    --clean \
    --if-exists \
    --no-owner \
    --no-privileges \
    --dbname="$target_url" \
    "$dump_file"

  echo "[$SCRIPT_NAME] Restore completed successfully."
}

cmd_verify() {
  local dump_file="${1:-}"
  if [[ -z "$dump_file" || ! -f "$dump_file" ]]; then
    echo "[$SCRIPT_NAME] ERROR: Dump file not found: '$dump_file'" >&2
    exit 1
  fi

  require_cmd psql
  require_cmd pg_restore
  verify_sidecar_checksum "$dump_file"

  local base_url admin_url temp_db temp_url
  base_url="$(normalize_pg_url "$DEFAULT_DB_URL")"
  admin_url="${base_url%/*}/postgres"
  temp_db="staj_restore_verify_$(date -u +%Y%m%d%H%M%S)_$$"
  temp_url="${base_url%/*}/${temp_db}"

  cleanup() {
    psql "$admin_url" -v ON_ERROR_STOP=0 -c "DROP DATABASE IF EXISTS \"${temp_db}\";" >/dev/null 2>&1 || true
  }
  trap cleanup EXIT

  psql "$admin_url" -v ON_ERROR_STOP=1 -c "CREATE DATABASE \"${temp_db}\";"
  pg_restore --no-owner --no-privileges --dbname="$temp_url" "$dump_file"

  local tbl exists
  for tbl in "${EXPECTED_TABLES[@]}"; do
    exists="$(psql "$temp_url" -tAc "SELECT to_regclass('public.${tbl}') IS NOT NULL;")"
    if [[ "$exists" != "t" ]]; then
      echo "[$SCRIPT_NAME] ERROR: Expected table 'public.${tbl}' missing in verified dump!" >&2
      exit 1
    fi
  done

  echo "[$SCRIPT_NAME] Verification succeeded for all ${#EXPECTED_TABLES[@]} tables."
}

case "${1:-}" in
  backup)
    shift
    cmd_backup "$@"
    ;;
  restore)
    shift
    cmd_restore "$@"
    ;;
  verify)
    shift
    cmd_verify "$@"
    ;;
  -h|--help|"")
    usage
    exit 0
    ;;
  *)
    echo "[$SCRIPT_NAME] ERROR: Unknown command '$1'" >&2
    usage >&2
    exit 1
    ;;
esac
