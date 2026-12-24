#!/bin/bash
# OSINT Intel - Database Restore Script
# Usage: ./restore.sh /backups/postgres/osint_db_daily_20260719_020000.sql.gz
# WARNING: This will overwrite the current database!
#
# Variables:
#   DB_CONTAINER     si se define, psql corre dentro de ese contenedor (docker exec). Ej.: osint_db
#   PGPASSWORD       contraseña de la BD (se pasa por nombre, no se imprime)
#   RESTORE_CONFIRM  "yes" para restaurar sin preguntar (automatización). Sin esto y sin terminal
#                    interactiva, el script aborta en vez de quedarse esperando.

set -euo pipefail

if [ $# -eq 0 ]; then
    echo "Usage: $0 <backup_file.sql.gz>"
    echo ""
    echo "Available backups:"
    ls -lh "${BACKUP_DIR:-/backups/postgres}"/osint_db_*.sql.gz 2>/dev/null || echo "  No backups found"
    exit 1
fi

BACKUP_FILE="$1"
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5433}"
DB_NAME="${DB_NAME:-osint_db}"
DB_USER="${DB_USER:-osint}"
DB_CONTAINER="${DB_CONTAINER:-}"

if [ ! -f "${BACKUP_FILE}" ]; then
    echo "ERROR: Backup file not found: ${BACKUP_FILE}" >&2
    exit 1
fi

# PR-73: validar el fichero antes de tocar la base. Un backup corrupto no debe dejarla vacía.
if ! gzip -t "${BACKUP_FILE}" 2>/dev/null; then
    echo "ERROR: backup corrupto o incompleto. La base no se ha modificado." >&2
    exit 3
fi

echo "WARNING: This will overwrite the database '${DB_NAME}'!"
echo "Backup file: ${BACKUP_FILE}"

CONFIRM="${RESTORE_CONFIRM:-}"
if [ -z "${CONFIRM}" ]; then
    if [ ! -t 0 ]; then
        echo "ERROR: sin terminal interactiva. Define RESTORE_CONFIRM=yes para confirmar." >&2
        exit 1
    fi
    read -r -p "Continue? (yes/no): " CONFIRM
fi
if [ "${CONFIRM}" != "yes" ]; then
    echo "Aborted."
    exit 0
fi

# psql en el contenedor o en el host, según DB_CONTAINER.
run_psql() {
    if [ -n "${DB_CONTAINER}" ]; then
        docker exec -i -e PGPASSWORD "${DB_CONTAINER}" psql -U "${DB_USER}" "$@"
    else
        psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" "$@"
    fi
}

echo "[$(date)] Restoring from ${BACKUP_FILE}..."

# Drop and recreate database
run_psql -d postgres -c \
    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '${DB_NAME}' AND pid != pg_backend_pid();" >/dev/null 2>&1 || true
run_psql -d postgres -c "DROP DATABASE IF EXISTS ${DB_NAME};"
run_psql -d postgres -c "CREATE DATABASE ${DB_NAME};"

# Restore from backup: cualquier error SQL aborta y revierte todo (no deja una base a medias con exit 0).
gunzip -c "${BACKUP_FILE}" | run_psql -d "${DB_NAME}" --quiet -v ON_ERROR_STOP=1 --single-transaction

echo "[$(date)] Restore complete. Run 'docker compose restart backend' to apply."
