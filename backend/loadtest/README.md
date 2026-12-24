# Pruebas de carga (Locust)

Escenario de lectura para medir la API bajo concurrencia (PW-T03). Vive fuera de `tests/`
porque no es una prueba unitaria: necesita el stack levantado y tarda minutos.

## Requisitos

- Stack de desarrollo arriba: `docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d`.
- Locust instalado: `pip install -r requirements-dev.txt` (dentro de `backend/`).
- Credenciales de un usuario existente en el entorno local. No crear cuentas de prueba.

## Ejecucion

Desde `backend/`, en PowerShell (las credenciales se leen de `.env` sin mostrarse):

```powershell
New-Item -ItemType Directory -Force loadtest\resultados | Out-Null
$env:LOCUST_USER = (Select-String -Path .env -Pattern '^ADMIN_USERNAME=' | ForEach-Object { $_.Line.Split('=',2)[1] })
$env:LOCUST_PASSWORD = (Select-String -Path .env -Pattern '^ADMIN_PASSWORD=' | ForEach-Object { $_.Line.Split('=',2)[1] })
.\venv\Scripts\locust.exe -f loadtest\locustfile.py --host http://127.0.0.1:8001 --headless --users 50 --spawn-rate 10 --run-time 2m --csv loadtest\resultados\50u
```

Repetir con `--users 10` y `--users 100`. Los resultados quedan en `loadtest/resultados/`
(CSV, ignorado por git).

## Limitaciones conocidas

- **Rate limiting:** la API limita peticiones por IP. Con todos los usuarios desde la misma IP,
  parte de las respuestas serán `429`. Locust las cuenta como fallos; el informe debe separar
  los `429` de los errores reales.
- **Excluidos:** `/raw-items/ingest-*` (Kafka y scraping externo) y `/dashboard/resumen`
  (fuentes externas). Medirlos requiere mocks, no carga real.

## Criterios (PW-T03)

Throughput máximo, latencia p95 bajo carga y punto de saturación, con el resultado en
`docs/audit/19_CHANGES_APPLIED.md`.
