# Plan DevSecOps — OSINT Intel

## 1. Resumen ejecutivo

Este documento evalúa la infraestructura CI/CD actual del proyecto OSINT Intel, identifica carencias en seguridad del pipeline (shift-left) y deployment automatizado, y propone un plan de evolución hacia DevSecOps completo. El proyecto tiene un CI funcional con herramientas básicas de seguridad, pero carece de CD pipeline, container scanning, secret scanning y DAST.

**Objetivo:** Establecer un pipeline DevSecOps que integre seguridad en cada etapa del ciclo de vida del desarrollo, desde código hasta producción.

## 2. Estado actual

### 2.1 Pipeline CI (GitHub Actions)

| Herramienta | Tipo | Integración | Estado |
|---|---|---|---|
| `bandit` | SAST (Python) | GitHub Actions | Implementado |
| `ruff` | Linting (Python) | GitHub Actions | Implementado |
| `pip-audit` | Dependency scanning | GitHub Actions | Implementado |
| `mypy` | Type checking (Python) | GitHub Actions | Implementado |

### 2.2 Pipeline actual: GitHub Actions

```yaml
# .github/workflows/ci.yml (estructura actual)
name: CI Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  lint-and-type:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install -r requirements.txt
      - run: ruff check .
      - run: mypy app/

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install bandit pip-audit
      - run: bandit -r app/ -f json -o bandit-report.json
      - run: pip-audit --format json

  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install -r requirements.txt
      - run: pytest tests/ -v --tb=short
```

### 2.3 Docker Compose (producción)

| Servicio | Imagen | Estado |
|---|---|---|
| PostgreSQL 15 | `postgres:15` | Implementado |
| Redis 7 | `redis:7` | Implementado |
| Kafka 7.5 | `confluentinc/cp-kafka:7.5.0` | Implementado |
| Zookeeper | `confluentinc/cp-zookeeper:7.5.0` | Implementado |
| Backend | Custom Dockerfile | Implementado |
| Frontend | Custom Dockerfile + nginx | Implementado |

### 2.4 Lo que SÍ funciona

| Aspecto | Estado |
|---|---|
| Linting automático en PRs | Funcional |
| Type checking en PRs | Funcional |
| SAST básico (bandit) | Funcional |
| Dependency scanning (pip-audit) | Funcional |
| Tests automatizados | Funcional |
| Separación dev/prod Docker | Funcional |
| Healthchecks en compose | Funcional |

## 3. Carencias detectadas

### 3.1 Sin CD pipeline

| Aspecto | Problema |
|---|---|
| No hay deployment automatizado | Deploy manual o por script |
| No hay staging environment | No hay entorno intermedio para validar |
| No hay rollback automático | Si el deploy falla, se revierte manualmente |
| No hay deployment strategy | Sin blue-green, canary, o rolling updates |
| No hay smoke tests post-deploy | No se verifica que la app funcione tras deploy |

**Impacto:** Los deploys son manuales, lentos y propensos a errores humanos.

### 3.2 Sin container scanning

| Aspecto | Problema |
|---|---|
| No hay Trivy/Snyk | No se escanean imágenes Docker por vulnerabilidades |
| No hay verificación de base images | No se verifica que `postgres:15`, `redis:7` etc. estén actualizados |
| No hay scanning de Dockerfiles | No se detectan prácticas inseguras en Dockerfiles |
| No hay signing de imágenes | No se verifica integridad de imágenes construidas |

**Impacto:** Vulnerabilidades en dependencias de contenedores pasan a producción sin detección.

### 3.3 Sin secret scanning

| Aspecto | Problema |
|---|---|
| No hay gitleaks | No se detectan secrets hardcodeados en el código |
| No hay detect-secrets | No se usa herramienta alternativa de detección |
| No hay pre-commit hooks | No se verifican secrets antes de commit |
| No hay gestión de secrets | Secrets probablemente en variables de entorno o archivos |

**Impacto:** API keys, tokens o credenciales podrían filtrarse al repositorio.

### 3.4 SAST limitado

| Aspecto | Problema |
|---|---|
| Solo bandit para Python | No hay SAST para TypeScript/JavaScript |
| Sin semgrep | No hay reglas personalizadas de seguridad |
| Sin CodeQL | No hay análisis semántico profundo |
| Sin análisis de datos flujos | No se rastrea flujo de datos sensibles |

### 3.5 Sin DAST

| Aspecto | Problema |
|---|---|
| No hay OWASP ZAP | No se escanean endpoints en runtime |
| No hay testing de autenticación | No se verifica que la auth funcione correctamente |
| No hay testing de autorización | No se verifica que los permisos se apliquen |
| No hay testing de inyección | No se prueba SQL injection, XSS, etc. |

### 3.6 Sin dependency review

| Aspecto | Problema |
|---|---|
| No hay Dependabot | No se actualizan dependencias automáticamente |
| No hay Snyk | No hay análisis de vulnerabilidades en dependencias |
| No hay renovate | No hay automerge de patches de seguridad |
| No hay SBOM | No se genera Software Bill of Materials |

### 3.7 Sin infraestructura como código (IaC)

| Aspecto | Problema |
|---|---|
| Docker Compose manual | No hay Terraform/Ansible |
| No hay environments como código | Staging/prod se configuran manualmente |
| No hay drift detection | No se detecta infraestructura desconfigurada |

## 4. Recomendaciones

### 4.1 CD Pipeline: GitHub Actions con staging → producción

#### Estructura propuesta

```yaml
# .github/workflows/cd.yml
name: CD Pipeline

on:
  push:
    branches: [main]
  workflow_dispatch:
    inputs:
      environment:
        description: 'Target environment'
        required: true
        default: 'staging'
        type: choice
        options:
          - staging
          - production

jobs:
  build-and-push:
    runs-on: ubuntu-latest
    outputs:
      image-tag: ${{ steps.meta.outputs.version }}
    steps:
      - uses: actions/checkout@v4
      
      - name: Build Docker image
        run: docker build -t osint-intel-backend:${{ github.sha }} ./backend
      
      - name: Push to registry
        run: |
          docker tag osint-intel-backend:${{ github.sha }} \
            registry.osint.pe/osint-intel-backend:${{ github.sha }}
          docker push registry.osint.pe/osint-intel-backend:${{ github.sha }}

  deploy-staging:
    needs: build-and-push
    if: github.event.inputs.environment == 'staging' || github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    environment: staging
    steps:
      - name: Deploy to staging
        run: |
          ssh deploy@staging.osint.pe "
            docker pull registry.osint.pe/osint-intel-backend:${{ needs.build-and-push.outputs.image-tag }}
            docker-compose -f docker-compose.staging.yml up -d
          "
      
      - name: Smoke tests
        run: |
          sleep 30
          curl -f https://staging.osint.pe/health || exit 1
          curl -f https://staging.osint.pe/health/ready || exit 1

  deploy-production:
    needs: deploy-staging
    if: github.event.inputs.environment == 'production'
    runs-on: ubuntu-latest
    environment: production
    steps:
      - name: Deploy to production
        run: |
          ssh deploy@prod.osint.pe "
            docker pull registry.osint.pe/osint-intel-backend:${{ needs.build-and-push.outputs.image-tag }}
            docker-compose -f docker-compose.prod.yml up -d
          "
      
      - name: Smoke tests
        run: |
          sleep 30
          curl -f https://api.osint.pe/health || exit 1
          curl -f https://api.osint.pe/health/ready || exit 1
      
      - name: Rollback on failure
        if: failure()
        run: |
          ssh deploy@prod.osint.pe "
            docker-compose -f docker-compose.prod.yml down
            docker tag registry.osint.pe/osint-intel-backend:previous \
              registry.osint.pe/osint-intel-backend:current
            docker-compose -f docker-compose.prod.yml up -d
          "
```

### 4.2 Container Scanning: Trivy

```yaml
# .github/workflows/container-security.yml
name: Container Security Scan

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  trivy-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Build Docker image
        run: docker build -t osint-intel-backend:scan ./backend
      
      - name: Run Trivy vulnerability scanner
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: 'osint-intel-backend:scan'
          format: 'sarif'
          output: 'trivy-results.sarif'
          severity: 'CRITICAL,HIGH'
          exit-code: '1'
      
      - name: Upload Trivy scan results
        uses: github/codeql-action/upload-sarif@v3
        if: always()
        with:
          sarif_file: 'trivy-results.sarif'

  trivy-config:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Run Trivy config scanner
        uses: aquasecurity/trivy-action@master
        with:
          scan-type: 'config'
          scan-ref: '.'
          format: 'table'
          severity: 'CRITICAL,HIGH'
          exit-code: '1'
```

### 4.3 Secret Scanning: Gitleaks

```yaml
# .github/workflows/secret-scanning.yml
name: Secret Scanning

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  gitleaks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      
      - name: Run Gitleaks
        uses: gitleaks/gitleaks-action@v2
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
      
      - name: Upload results
        uses: actions/upload-artifact@v4
        if: failure()
        with:
          name: gitleaks-report
          path: results/
```

#### Pre-commit hook

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.18.0
    hooks:
      - id: gitleaks

  - repo: https://github.com/psf/black
    rev: 24.3.0
    hooks:
      - id: black

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.3.0
    hooks:
      - id: ruff
```

### 4.4 Dependency Review: Dependabot

```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: "pip"
    directory: "/backend"
    schedule:
      interval: "weekly"
    open-pull-requests-limit: 10
    labels:
      - "dependencies"
      - "security"
    groups:
      security-updates:
        patterns:
          - "*"
        update-types:
          - "patch"
          - "minor"

  - package-ecosystem: "npm"
    directory: "/frontend"
    schedule:
      interval: "weekly"
    open-pull-requests-limit: 10
    labels:
      - "dependencies"
      - "security"

  - package-ecosystem: "docker"
    directory: "/"
    schedule:
      interval: "weekly"
    open-pull-requests-limit: 5

  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "weekly"
    open-pull-requests-limit: 5
```

### 4.5 SAST mejorado: Semgrep + CodeQL

```yaml
# .github/workflows/sast.yml
name: SAST

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  semgrep:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Run Semgrep
        uses: semgrep/semgrep-action@v1
        with:
          config: >-
            p/python
            p/fastapi
            p/owasp-top-ten
            p/security-audit
          generateSarif: true
      
      - name: Upload SARIF
        uses: github/codeql-action/upload-sarif@v3
        if: always()
        with:
          sarif_file: semgrep.sarif

  codeql:
    runs-on: ubuntu-latest
    permissions:
      security-events: write
    steps:
      - uses: actions/checkout@v4
      
      - name: Initialize CodeQL
        uses: github/codeql-action/init@v3
        with:
          languages: javascript-typescript
      
      - name: Autobuild
        uses: github/codeql-action/autobuild@v3
      
      - name: Perform CodeQL Analysis
        uses: github/codeql-action/analyze@v3
```

### 4.6 DAST: OWASP ZAP

```yaml
# .github/workflows/dast.yml
name: DAST - OWASP ZAP

on:
  workflow_dispatch:
  schedule:
    - cron: '0 6 * * 1'  # Lunes a las 6 AM

jobs:
  zap-baseline:
    runs-on: ubuntu-latest
    steps:
      - name: ZAP Baseline Scan
        uses: zaproxy/action-baseline@v0.12.0
        with:
          target: ${{ secrets.STAGING_URL }}
          rules_file_name: '.zap-rules.tsv'
          cmd_options: '-a'

  zap-api:
    runs-on: ubuntu-latest
    steps:
      - name: ZAP API Scan
        uses: zaproxy/action-api-scan@v0.7.0
        with:
          target: ${{ secrets.STAGING_URL }}/openapi.json
          format: openapi
          cmd_options: '-a'
```

### 4.7 Pipeline completo integrado

```
┌──────────────────────────────────────────────────────────────┐
│                   DEVSECOPS PIPELINE                          │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────┐                                             │
│  │  Developer   │──commit──►┌─────────────────────────────┐  │
│  │  (local)     │           │     PRE-COMMIT HOOKS         │  │
│  └─────────────┘           │  - gitleaks (secrets)         │  │
│                            │  - ruff (linting)             │  │
│                            │  - black (formatting)         │  │
│                            └──────────────┬──────────────┘  │
│                                           │                  │
│                                           ▼                  │
│                            ┌─────────────────────────────┐  │
│                            │      GITHUB ACTIONS CI       │  │
│                            │                              │  │
│                            │  ┌────────────────────────┐  │  │
│                            │  │ 1. Lint & Type Check   │  │  │
│                            │  │    ruff, mypy          │  │  │
│                            │  └───────────┬────────────┘  │  │
│                            │              │                │  │
│                            │  ┌───────────▼────────────┐  │  │
│                            │  │ 2. Unit Tests (pytest) │  │  │
│                            │  └───────────┬────────────┘  │  │
│                            │              │                │  │
│                            │  ┌───────────▼────────────┐  │  │
│                            │  │ 3. Security Scans      │  │  │
│                            │  │    bandit, semgrep,     │  │  │
│                            │  │    gitleaks, pip-audit  │  │  │
│                            │  └───────────┬────────────┘  │  │
│                            │              │                │  │
│                            │  ┌───────────▼────────────┐  │  │
│                            │  │ 4. Build Docker Image  │  │  │
│                            │  └───────────┬────────────┘  │  │
│                            │              │                │  │
│                            │  ┌───────────▼────────────┐  │  │
│                            │  │ 5. Container Scan      │  │  │
│                            │  │    Trivy (CRITICAL/HIGH)│  │  │
│                            │  └───────────┬────────────┘  │  │
│                            │              │                │  │
│                            │  ┌───────────▼────────────┐  │  │
│                            │  │ 6. Push to Registry    │  │  │
│                            │  └───────────┬────────────┘  │  │
│                            └──────────────┬──────────────┘  │
│                                           │                  │
│                                           ▼                  │
│                            ┌─────────────────────────────┐  │
│                            │      CD PIPELINE             │  │
│                            │                              │  │
│                            │  ┌────────────────────────┐  │  │
│                            │  │ 7. Deploy Staging      │  │  │
│                            │  └───────────┬────────────┘  │  │
│                            │              │                │  │
│                            │  ┌───────────▼────────────┐  │  │
│                            │  │ 8. Smoke Tests         │  │  │
│                            │  │    + E2E (Playwright)  │  │  │
│                            │  └───────────┬────────────┘  │  │
│                            │              │                │  │
│                            │  ┌───────────▼────────────┐  │  │
│                            │  │ 9. Manual Approval     │  │  │
│                            │  │    (production only)   │  │  │
│                            │  └───────────┬────────────┘  │  │
│                            │              │                │  │
│                            │  ┌───────────▼────────────┐  │  │
│                            │  │ 10. Deploy Production  │  │  │
│                            │  └───────────┬────────────┘  │  │
│                            │              │                │  │
│                            │  ┌───────────▼────────────┐  │  │
│                            │  │ 11. Post-deploy Tests  │  │  │
│                            │  │    + Monitoring        │  │  │
│                            │  └────────────────────────┘  │  │
│                            └─────────────────────────────┘  │
│                                                              │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │              PERIÓDICO (semanal)                        │ │
│  │  - Dependabot: actualizaciones de dependencias         │ │
│  │  - OWASP ZAP: DAST completo                            │ │
│  │  - License audit: verificación de licencias            │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

## 5. Plan de evolución por fase

### Fase Piloto (actual)

| Aspecto | Estado | Acción |
|---|---|---|
| bandit (SAST Python) | Implementado | Mantener |
| ruff (linting) | Implementado | Mantener |
| pip-audit (dependencies) | Implementado | Mantener |
| mypy (type checking) | Implementado | Mantener |
| pytest (tests) | Implementado | Mantener |
| **Total piloto** | **Suficiente** | CI básico funcional |

### Fase Producción

| Aspecto | Estado | Acción requerida |
|---|---|---|
| CD pipeline (staging → prod) | Pendiente | Implementar GitHub Actions CD |
| Container scanning (Trivy) | Pendiente | Agregar a pipeline CI |
| Secret scanning (Gitleaks) | Pendiente | Agregar pre-commit + CI |
| Dependabot | Pendiente | Configurar `dependabot.yml` |
| Semgrep (SAST avanzado) | Pendiente | Agregar a pipeline CI |
| Smoke tests post-deploy | Pendiente | Implementar en CD |
| Rollback automático | Pendiente | Implementar en CD |

### Fase Estado (Madurez completa)

| Aspecto | Estado | Acción requerida |
|---|---|---|
| OWASP ZAP (DAST) | Pendiente | Configurar scanning semanal |
| CodeQL (análisis semántico) | Pendiente | Habilitar para JavaScript |
| SBOM generation | Pendiente | Integrar en pipeline de build |
| Image signing (cosign) | Pendiente | Firmar imágenes Docker |
| License compliance | Pendiente | Verificar licencias de deps |
| Chaos engineering | Pendiente | Simular fallos en staging |
| Policy as Code (OPA) | Pendiente | Validar configuraciones |

## 6. Métricas DevSecOps

### 6.1 Métricas de pipeline

| Métrica | Objetivo | Medición |
|---|---|---|
| Build time | < 10 min | GitHub Actions metrics |
| Test execution time | < 5 min | pytest timing |
| Security scan time | < 3 min | bandit/semgrep timing |
| Deploy frequency | > 1/día | CD pipeline runs |
| Lead time for changes | < 1 hora | commit → production |
| Change failure rate | < 5% | deployments que requieren rollback |
| Mean time to recovery (MTTR) | < 1 hora | incidents resueltos |

### 6.2 Métricas de seguridad

| Métrica | Objetivo | Herramienta |
|---|---|---|
| Critical vulnerabilities | 0 en producción | Trivy, pip-audit |
| High vulnerabilities | < 5 en producción | Trivy, pip-audit |
| Secrets in code | 0 | Gitleaks |
| Dependencies updated | > 90% al día | Dependabot |
| SAST findings resolved | > 95% | bandit, semgrep |
| DAST findings resolved | > 90% | OWASP ZAP |

## 7. Estimación de esfuerzo

| Componente | Fase | Esfuerzo estimado | Dependencias |
|---|---|---|---|
| CD pipeline (staging → prod) | Producción | 5-8 días | Registry de imágenes |
| Trivy container scanning | Producción | 1-2 días | Ninguna |
| Gitleaks secret scanning | Producción | 1-2 días | Pre-commit hooks |
| Dependabot configuration | Producción | 0.5 días | Ninguna |
| Semgrep SAST | Producción | 2-3 días | Ninguna |
| Smoke tests post-deploy | Producción | 2-3 días | CD pipeline |
| OWASP ZAP DAST | Estado | 2-3 días | Staging environment |
| CodeQL analysis | Estado | 1-2 días | Ninguna |
| SBOM generation | Estado | 1-2 días | Build pipeline |
| Image signing (cosign) | Estado | 1-2 días | Registry |

**Total estimado:** 17-29 días de desarrollo para DevSecOps completo.

## 8. Prioridades

1. **Crítico:** CD pipeline con staging (deploy automatizado y seguro)
2. **Alto:** Trivy container scanning (vulnerabilidades en imágenes)
3. **Alto:** Gitleaks secret scanning (filtración de credenciales)
4. **Alto:** Dependabot (actualizaciones de dependencias)
5. **Medio:** Semgrep SAST (análisis avanzado)
6. **Medio:** Smoke tests post-deploy (verificación automatizada)
7. **Bajo:** OWASP ZAP, CodeQL, SBOM, image signing
