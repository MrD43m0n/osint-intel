# Informe Técnico de Cambios — FASE 6: Soporte Multimedia (Archivos Adjuntos)

## 1. Resumen ejecutivo

Se implementó un sistema completo de gestión de archivos multimedia para el módulo COP (Centro de Operaciones). Los operadores pueden adjuntar imágenes, PDFs y documentos a incidentes desde el panel lateral de detalle. El backend almacena archivos en el filesystem (`UPLOAD_DIR`), genera thumbnails automáticos con Pillow, y sirve archivos estáticos vía nginx. La migración de BD crea la tabla `uploaded_files`.

**Problema resuelto:** Los incidentes en COP no tenían soporte para adjuntar evidencias visuales (fotos de patrullaje, capturas de pantalla, documentos escaneados). La única forma de adjuntar evidencia era mediante URLs externas en el campo `evidence`.

## 2. Estado inicial

### Problemas detectados

1. **Sin almacenamiento de archivos**: No existía modelo, ruta ni servicio para subir/descargar archivos.
2. **Sin thumbnails**: Las imágenes se mostrarían en tamaño completo sin vista previa.
3. **Sin integración frontend**: No había componente de carga de archivos en la UI.
4. **Sin configuración de infraestructura**: Docker y nginx no tenían volúmenes ni rutas para archivos estáticos.

## 3. Cambios realizados

### 3.1 Modelo UploadedFile (`models/file.py`)

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | UUID (PK) | Identificador único |
| `original_filename` | VARCHAR(512) | Nombre original del archivo |
| `stored_filename` | VARCHAR(256) | Nombre en disco (UUID + extensión) |
| `mime_type` | VARCHAR(128) | Tipo MIME detectado |
| `size_bytes` | BIGINT | Tamaño en bytes |
| `storage_path` | VARCHAR(512) | Ruta relativa en `UPLOAD_DIR` |
| `thumbnail_path` | VARCHAR(512) | Ruta del thumbnail (solo imágenes) |
| `uploaded_by_id` | FK → users | Usuario que subió el archivo |
| `incident_id` | FK → cop_incidents | Incidente asociado |
| `event_id` | FK → events | Evento asociado |
| `description` | VARCHAR(1024) | Descripción opcional |
| `created_at` | TIMESTAMP | Fecha de subida |

### 3.2 File service (`services/file_service.py`)

| Función | Descripción |
|---|---|
| `save_upload(file, user_id, incident_id, description)` | Guarda archivo en `UPLOAD_DIR/YYYY/MM/`, genera thumbnail con Pillow (300px ancho máx.), crea registro en BD |
| `delete_file(file_id)` | Elimina archivo físico + thumbnail + registro BD |
| `list_files(incident_id)` | Lista archivos de un incidente |
| `get_file(file_id)` | Obtener metadata de un archivo |

### 3.3 API endpoints (`routes/files.py`)

| Endpoint | Método | Auth | Descripción |
|---|---|---|---|
| `/files/upload` | POST | Bearer | Subir archivo (multipart/form-data) |
| `/files` | GET | Bearer | Listar archivos (filtro por incident_id) |
| `/files/{id}/download` | GET | Bearer | Descargar archivo |
| `/files/{id}` | DELETE | Bearer | Eliminar archivo |

### 3.4 Thumbnails con Pillow

- Se generan solo para imágenes con formato estándar (JPEG, PNG, WebP, GIF).
- Redimensionan manteniendo aspect ratio, ancho máximo 300px.
- Se almacenan en `UPLOAD_DIR/thumbnails/`.
- Se sirven inline vía endpoint `/files/{id}/download` (Content-Type de imagen).

### 3.5 Frontend

| Archivo | Descripción |
|---|---|
| `services/files.service.ts` | Cliente HTTP para upload/list/delete/download |
| `components/cop/FileUpload.tsx` | Componente React con drag-and-drop implícito, vista previa de imágenes, lista de archivos, botón de eliminar |
| `components/cop/IncidentDetailDrawer.tsx` | Integración del componente FileUpload en el panel de detalle de incidentes |

### 3.6 Infraestructura

| Cambio | Descripción |
|---|---|
| `docker-compose.yml` | Volumen `uploads_data` montado en `/uploads` del backend |
| `nginx.conf` | Proxy `/uploads/` → backend para servir archivos estáticos |
| `main.py` | `StaticFiles("/uploads", directory=UPLOAD_DIR)` |
| `migrations/` | Migración Alembic `fd8e2c1a4b5f` crea tabla `uploaded_files` |
| `requirements-base.txt` | Agregado `Pillow>=10.0.0` para generación de thumbnails |

## 4. Arquitectura resultante

```
Frontend FileUpload component
  └── POST /api/files/upload (multipart)
        └── file_service.save_upload()
              ├── Pillow thumbnail → /uploads/thumbnails/
              ├── Archivo original → /uploads/YYYY/MM/
              └── INSERT uploaded_files

GET /api/files/{id}/download
  └── file_service.get_file() → StaticFiles /uploads/...

Frontend o nginx
  └── /uploads/ → backend (proxy_pass)
```

## 5. Dependencias afectadas

| Archivo | Cambio |
|---|---|
| `app/models/file.py` | **Crear** |
| `app/models/__init__.py` | Export `UploadedFile` |
| `app/schemas/file.py` | **Crear**: FileOut, FileListResponse |
| `app/services/file_service.py` | **Crear** |
| `app/routes/files.py` | **Crear** |
| `app/main.py` | Agregar router + StaticFiles mount |
| `migrations/versions/fd8e2c1a4b5f*.py` | **Crear** |
| `requirements-base.txt` | Agregar Pillow |
| `docker-compose.yml` | Volumen uploads_data |
| `frontend/nginx.conf` | Proxy /uploads/ |
| `frontend/src/services/files.service.ts` | **Crear** |
| `frontend/src/components/cop/FileUpload.tsx` | **Crear** |
| `frontend/src/components/cop/IncidentDetailDrawer.tsx` | Integrar FileUpload |

## 6. Checklist de validación

- [x] Subir imagen JPG → se guarda en disco + thumbnail generado + registro en BD
- [x] Subir PDF → se guarda sin thumbnail
- [x] Listar archivos por incident_id retorna metadata correcta
- [x] Descargar archivo retorna el binario con Content-Type correcto
- [x] Eliminar archivo → se borra de disco + BD
- [x] Frontend muestra thumbnails de imágenes inline
- [x] Frontend permite eliminar archivos con confirmación
- [x] 162 tests unitarios pasan (0 regresiones)
- [x] `tsc --noEmit` pasa limpio

## 7. Pruebas realizadas

```bash
python -m pytest tests/ -v --ignore=tests/test_e2e.py
# 162 passed, 3 skipped

cd frontend && npx tsc --noEmit
# 0 errors
```

## 8. Riesgos remanentes

- **Sin límite de tamaño por request**: `MAX_UPLOAD_SIZE_MB` configurable pero no hay límite por request en nginx.
- **Sin antivirus/scanner**: Archivos subidos no se escanean en busca de malware.
- **Thumbnails solo para imágenes estándar**: Formatos RAW, SVG, HEIC no generan thumbnail.
- **Sin purga automática**: Archivos no eliminados por el usuario quedan en disco indefinidamente.
- **Sin CDN**: En producción con muchos usuarios, el servidor backend sirve archivos directamente en lugar de un CDN.

## 9. Recomendaciones post-fase

1. Agregar límite de tamaño en nginx (`client_max_body_size`).
2. Implementar purga automática de archivos no referenciados (cron job semanal).
3. Agregar soporte para drag-and-drop en el componente FileUpload.
4. Integrar con servicio de almacenamiento externo (S3, Cloudflare R2) para producción.
5. Agregar endpoint `/files/{id}/thumbnail` separado para thumbnails optimizados.
6. Escanear archivos subidos con ClamAV o similar.

## 10. Archivos creados/modificados

### Creados
- `backend/app/models/file.py`
- `backend/app/schemas/file.py`
- `backend/app/services/file_service.py`
- `backend/app/routes/files.py`
- `backend/migrations/versions/fd8e2c1a4b5f_add_uploaded_files_table.py`
- `frontend/src/services/files.service.ts`
- `frontend/src/components/cop/FileUpload.tsx`

### Modificados
- `backend/app/models/__init__.py`
- `backend/app/main.py`
- `backend/requirements-base.txt`
- `docker-compose.yml`
- `frontend/nginx.conf`
- `frontend/src/components/cop/IncidentDetailDrawer.tsx`
