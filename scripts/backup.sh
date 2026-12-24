#!/bin/bash
# OSINT Intel - Database Backup Script
# Usage: ./backup.sh [daily|weekly|manual]
# Cron example: 0 2 * * * /path/to/backup.sh daily
#
# Variables:
#   DB_CONTAINER  si se define, pg_dump corre dentro de ese contenedor (docker exec), así no hace
#                 falta instalar PostgreSQL en el host. Ej.: DB_CONTAINER=osint_db
#   PGPASSWORD    contraseña de la BD (se pasa al contenedor por nombre, no se imprime).

set -euo pipefail

# REL-4: el dump contiene hashes de contraseñas y datos personales; solo lo puede leer el dueño.
umask 077

BACKUP_TYPE="${1:-manual}"
BACKUP_DIR="${BACKUP_DIR:-/backups/postgres}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5433}"
DB_NAME="${DB_NAME:-osint_db}"
DB_USER="${DB_USER:-osint}"
DB_CONTAINER="${DB_CONTAINER:-}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/${DB_NAME}_${BACKUP_TYPE}_${TIMESTAMP}.sql.gz"

mkdir -p -m 700 "${BACKUP_DIR}"

# Un volcado a medias no debe quedar como si fuera un backup válido.
trap 'rm -f "${BACKUP_FILE}"' ERR

echo "[$(date)] Starting ${BACKUP_TYPE} backup of ${DB_NAME}..."

if [ -n "${DB_CONTAINER}" ]; then
    # -e PGPASSWORD toma el valor del entorno del host, sin ponerlo en la línea de comandos.
    docker exec -i -e PGPASSWORD "${DB_CONTAINER}" pg_dump \
        -U "${DB_USER}" -d "${DB_NAME}" \
        --no-owner --no-privileges --clean --if-exists \
        | gzip > "${BACKUP_FILE}"
else
    pg_dump -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
        --no-owner --no-privileges --clean --if-exists \
        | gzip > "${BACKUP_FILE}"
fi

FILESIZE=$(du -h "${BACKUP_FILE}" | cut -f1)
echo "[$(date)] Backup created: ${BACKUP_FILE} (${FILESIZE})"

# Verify backup integrity
if gzip -t "${BACKUP_FILE}" 2>/dev/null; then
    echo "[$(date)] Backup integrity: OK"
else
    echo "[$(date)] ERROR: Backup integrity check failed!" >&2
    exit 1
fi

# Cleanup old backups
find "${BACKUP_DIR}" -name "${DB_NAME}_*.sql.gz" -mtime +"${RETENTION_DAYS}" -delete
REMAINING=$(find "${BACKUP_DIR}" -name "${DB_NAME}_*.sql.gz" | wc -l)
echo "[$(date)] Retention: ${REMAINING} backups kept (retention: ${RETENTION_DAYS} days)"

echo "[$(date)] Backup complete: ${BACKUP_TYPE}"
