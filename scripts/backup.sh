#!/bin/bash
# OSINT Intel - Database Backup Script
# Usage: ./backup.sh [daily|weekly|manual]
# Cron example: 0 2 * * * /path/to/backup.sh daily

set -euo pipefail

BACKUP_TYPE="${1:-manual}"
BACKUP_DIR="${BACKUP_DIR:-/backups/postgres}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5433}"
DB_NAME="${DB_NAME:-osint_db}"
DB_USER="${DB_USER:-osint}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/${DB_NAME}_${BACKUP_TYPE}_${TIMESTAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"

echo "[$(date)] Starting ${BACKUP_TYPE} backup of ${DB_NAME}..."

pg_dump -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    --no-owner --no-privileges --clean --if-exists \
    | gzip > "${BACKUP_FILE}"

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
find "${BACKUP_DIR}" -name "${DB_NAME}_*.sql.gz" -mtime +${RETENTION_DAYS} -delete
REMAINING=$(find "${BACKUP_DIR}" -name "${DB_NAME}_*.sql.gz" | wc -l)
echo "[$(date)] Retention: ${REMAINING} backups kept (retention: ${RETENTION_DAYS} days)"

# Log rotation info
echo "[$(date)] Backup complete: ${BACKUP_TYPE}"
