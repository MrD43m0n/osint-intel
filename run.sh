#!/usr/bin/env bash
set -e

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_PORT=8001
FRONTEND_PORT=3000
BACKEND_LOG="/tmp/osint_backend.log"
FRONTEND_LOG="/tmp/osint_frontend.log"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'
BOLD='\033[1m'

echo -e "${CYAN}${BOLD}"
echo "=========================================="
echo "       OSINT INTEL - Inicio Rapido"
echo "=========================================="
echo -e "${NC}"

cleanup() {
    echo ""
    echo -e "${YELLOW}[+] Deteniendo servicios...${NC}"
    kill "$BACKEND_PID" 2>/dev/null || true
    kill "$FRONTEND_PID" 2>/dev/null || true
    wait "$BACKEND_PID" 2>/dev/null || true
    wait "$FRONTEND_PID" 2>/dev/null || true
    echo -e "${GREEN}[✓] Servicios detenidos${NC}"
}
trap cleanup EXIT INT TERM

check_deps() {
    local missing=0
    command -v docker &>/dev/null || { echo -e "${RED}[✗] docker no encontrado${NC}"; missing=1; }
    command -v python3 &>/dev/null || { echo -e "${RED}[✗] python3 no encontrado${NC}"; missing=1; }
    command -v node &>/dev/null || { echo -e "${RED}[✗] node no encontrado${NC}"; missing=1; }
    command -v npm &>/dev/null || { echo -e "${RED}[✗] npm no encontrado${NC}"; missing=1; }
    if [ $missing -eq 1 ]; then
        echo -e "${RED}Instala las dependencias faltantes y vuelve a intentarlo.${NC}"
        exit 1
    fi
}

kill_port() {
    local port=$1
    local pid
    pid=$(ss -tlnp "sport = :$port" 2>/dev/null | grep -oP 'pid=\K[0-9]+' | head -1)
    if [ -n "$pid" ]; then
        echo -e "${YELLOW}[!] Puerto $port ocupado por PID $pid. Finalizando...${NC}"
        kill "$pid" 2>/dev/null || true
        sleep 1
    fi
}

ensure_backend_env() {
    local env_file="$ROOT_DIR/backend/.env"
    if [ ! -f "$env_file" ]; then
        echo -e "${YELLOW}[~] Creando backend/.env con valores por defecto...${NC}"
        cat > "$env_file" <<-EOF
DATABASE_URL=postgresql://osint:osint@localhost:5433/osint_db
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
REDIS_URL=redis://localhost:6379/0

ENV=development
JWT_SECRET=$(python3 -c "import secrets; print(secrets.token_hex(32))")
CORS_ORIGINS=*

ADMIN_USERNAME=admin
ADMIN_PASSWORD=Admin1-$(od -An -N18 -tx1 /dev/urandom | tr -cd 0-9a-f)

NEWSAPI_API_KEY=
GNEWS_API_KEY=

INGESTION_ENABLED=false
INGESTION_INTERVAL_MINUTES=15
EOF
        echo -e "${GREEN}[✓] backend/.env creado${NC}"
    fi

    if ! grep -q "^ENV=" "$env_file"; then
        echo "ENV=development" >> "$env_file"
    fi

    if ! grep -q "^JWT_SECRET=" "$env_file" || grep -q '^JWT_SECRET=""$' "$env_file" 2>/dev/null; then
        local new_secret
        new_secret=$(python3 -c "import secrets; print(secrets.token_hex(32))")
        sed -i "s/^JWT_SECRET=.*/JWT_SECRET=$new_secret/" "$env_file"
        echo -e "${GREEN}[✓] JWT_SECRET generado${NC}"
    fi

    if ! grep -q "^INGESTION_ENABLED=" "$env_file"; then
        echo "INGESTION_ENABLED=false" >> "$env_file"
    fi
}

set_root_var() {
    local key="$1" value="$2" env_file="$ROOT_DIR/.env"
    if grep -q "^${key}=." "$env_file" 2>/dev/null; then
        return 0
    fi
    if grep -q "^${key}=" "$env_file" 2>/dev/null; then
        sed -i "s/^${key}=.*/${key}=${value}/" "$env_file"
    else
        echo "${key}=${value}" >> "$env_file"
    fi
}

ensure_root_env() {
    local env_file="$ROOT_DIR/.env"
    if [ ! -f "$env_file" ]; then
        echo -e "${YELLOW}[~] Creando .env raíz con credenciales locales de compose...${NC}"
        : > "$env_file"
    fi
    if ! grep -q "^DB_PASSWORD=." "$env_file"; then
        echo -e "${YELLOW}[!] DB_PASSWORD no definido en .env: se usa osint (solo local)${NC}"
    fi
    set_root_var DB_PASSWORD osint
    set_root_var REDIS_PASSWORD "$(od -An -N24 -tx1 /dev/urandom | tr -cd 0-9a-f)"
    REDIS_PASSWORD=$(sed -n s/^REDIS_PASSWORD=//p "$env_file" | tr -cd 0-9a-zA-Z)
    echo -e "${GREEN}[✓] .env raíz listo${NC}"
}

# ─── 1. Verificar dependencias ───
echo -e "${BOLD}[1/6] Verificando dependencias...${NC}"
check_deps
echo -e "${GREEN}[✓] Dependencias ok${NC}"

# ─── 2. Validar .env del backend ───
echo -e "${BOLD}[2/6] Configurando backend/.env...${NC}"
ensure_backend_env
ensure_root_env
echo -e "${GREEN}[✓] backend/.env listo${NC}"

# ─── 3. Infraestructura Docker (docker compose) ───
echo -e "${BOLD}[3/6] Infraestructura Docker...${NC}"

# Stop any existing containers that might conflict
for old in osint_db osint_redis osint_zookeeper osint_kafka; do
    if docker ps -a --format '{{.Names}}' 2>/dev/null | grep -q "^${old}$"; then
        echo -e "${YELLOW}[~] Deteniendo contenedor legacy: ${old}...${NC}"
        docker rm -f "$old" &>/dev/null || true
    fi
done

cd "$ROOT_DIR"

if docker compose version &>/dev/null 2>&1; then
    COMPOSE_CMD="docker compose"
elif command -v docker-compose &>/dev/null; then
    COMPOSE_CMD="docker-compose"
else
    echo -e "${RED}[✗] docker compose no encontrado. Instala Docker Compose v2.${NC}"
    exit 1
fi

echo -e "${YELLOW}[~] Levantando infraestructura (db, redis, zookeeper, kafka)...${NC}"
$COMPOSE_CMD -f docker-compose.yml -f docker-compose.dev.yml up -d db redis zookeeper kafka

# ─── 4. Esperar servicios ───
echo -e "${BOLD}[4/6] Esperando servicios...${NC}"

echo -n "  PostgreSQL..."
for i in $(seq 1 30); do
    if docker exec osint_db pg_isready -U osint -d osint_db &>/dev/null 2>&1; then
        echo -e " ${GREEN}listo${NC}"
        break
    fi
    [ "$i" -eq 30 ] && echo -e " ${RED}timeout${NC}"
    sleep 2
done

echo -n "  Redis..."
for i in $(seq 1 15); do
    if docker exec osint_redis sh -c 'redis-cli -a "$REDIS_PASSWORD" --no-auth-warning ping' 2>/dev/null | grep -q PONG; then
        echo -e " ${GREEN}listo${NC}"
        break
    fi
    [ "$i" -eq 15 ] && echo -e " ${RED}timeout${NC}"
    sleep 1
done

echo -n "  Kafka..."
for i in $(seq 1 45); do
    if docker exec osint_kafka bash -c 'timeout 5 /usr/bin/kafka-topics --bootstrap-server localhost:9092 --list' &>/dev/null 2>&1; then
        echo -e " ${GREEN}listo${NC}"
        break
    fi
    [ "$i" -eq 45 ] && echo -e " ${RED}timeout${NC}"
    sleep 2
done

echo -n "  Topics Kafka..."
for topic in raw-items nlp-results event-results risk-results alerts; do
    docker exec osint_kafka bash -c "timeout 10 /usr/bin/kafka-topics --bootstrap-server localhost:9092 --create --if-not-exists --topic '$topic' --partitions 3 --replication-factor 1" &>/dev/null || true
done
echo -e " ${GREEN}listos${NC}"

# ─── 5. Python backend ───
echo -e "${BOLD}[5/6] Backend Python...${NC}"
cd "$ROOT_DIR/backend"

if [ ! -d "venv" ]; then
    echo -e "${YELLOW}[~] Creando virtualenv...${NC}"
    python3 -m venv venv
fi

echo -n "  Instalando dependencias..."
export TMPDIR="${ROOT_DIR}/backend/.tmp_pip"
mkdir -p "$TMPDIR"
if ! ./venv/bin/pip install --cache-dir "${ROOT_DIR}/backend/.pip_cache" -q -r requirements.txt; then
    echo -e " ${RED}fallo${NC}"
    echo -e "${RED}[✗] Error al instalar dependencias. Revisa requirements.txt${NC}"
    rm -rf "$TMPDIR"
    exit 1
fi
rm -rf "$TMPDIR"
echo -e " ${GREEN}ok${NC}"

if ! ./venv/bin/python -c "import spacy" &>/dev/null; then
    echo -e "${YELLOW}[~] spacy no encontrado, instalando...${NC}"
    ./venv/bin/pip install -q spacy
fi

if ! ./venv/bin/python -c "import spacy; spacy.load('es_core_news_sm')" &>/dev/null; then
    echo -e "${YELLOW}[~] Descargando modelo spaCy...${NC}"
    ./venv/bin/python -m spacy download es_core_news_sm || {
        echo -e "${RED}[✗] Error al descargar modelo spaCy${NC}"
        exit 1
    }
fi

# ─── 6. Frontend + Iniciar servicios ───
echo -e "${BOLD}[6/6] Frontend + servicios...${NC}"
cd "$ROOT_DIR/frontend"

if [ ! -d "node_modules" ]; then
    echo -n "  Instalando dependencias frontend..."
    npm install &>/dev/null
    echo -e " ${GREEN}ok${NC}"
else
    echo -e "${GREEN}[✓] node_modules existe${NC}"
fi

kill_port $BACKEND_PORT
kill_port $FRONTEND_PORT

# Backend
echo -n "  Backend (:$BACKEND_PORT)..."
cd "$ROOT_DIR/backend"
ENV=development \
DATABASE_URL=postgresql://osint:osint@localhost:5433/osint_db \
KAFKA_BOOTSTRAP_SERVERS=localhost:9092 \
REDIS_URL=redis://:${REDIS_PASSWORD}@localhost:6379/0 \
INGESTION_ENABLED=false \
./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port $BACKEND_PORT --log-level warning &>"$BACKEND_LOG" &
BACKEND_PID=$!

BACKEND_OK=false
for i in $(seq 1 20); do
    if curl -s -o /dev/null http://localhost:$BACKEND_PORT/health 2>/dev/null; then
        echo -e " ${GREEN}listo${NC}"
        BACKEND_OK=true
        break
    fi
    [ "$i" -eq 20 ] && echo -e " ${RED}fallo — revisa $BACKEND_LOG${NC}"
    sleep 2
done

# Frontend
echo -n "  Frontend (:$FRONTEND_PORT)..."
cd "$ROOT_DIR/frontend"
npm run dev -- --host 0.0.0.0 --port $FRONTEND_PORT &>"$FRONTEND_LOG" &
FRONTEND_PID=$!

sleep 5
ACTUAL_PORT=$(grep -oP "Local:\s+http://localhost:\K[0-9]+" "$FRONTEND_LOG" 2>/dev/null | head -1)
if [ -n "$ACTUAL_PORT" ]; then FRONTEND_PORT=$ACTUAL_PORT; fi
echo -e " ${GREEN}http://localhost:$FRONTEND_PORT${NC}"

# ─── Verificacion ───
echo ""
echo -e "${BOLD}[✓] Verificando la plataforma...${NC}"

if [ "$BACKEND_OK" = true ]; then
    echo -e "  ${GREEN}[✓] Backend health: OK${NC}"
else
    echo -e "  ${RED}[✗] Backend no responde${NC}"
fi

# Test login
ADMIN_USER=$(grep "^ADMIN_USERNAME=" "$ROOT_DIR/backend/.env" 2>/dev/null | cut -d= -f2)
ADMIN_USER="${ADMIN_USER:-admin}"
ADMIN_PASS=$(grep "^ADMIN_PASSWORD=" "$ROOT_DIR/backend/.env" 2>/dev/null | cut -d= -f2)

LOGIN_RESP=$(curl -s -X POST http://localhost:$BACKEND_PORT/auth/login \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"$ADMIN_USER\",\"password\":\"$ADMIN_PASS\"}" 2>/dev/null)

if echo "$LOGIN_RESP" | python3 -c "import json,sys; d=json.load(sys.stdin); assert d.get('access_token')" 2>/dev/null; then
    echo -e "  ${GREEN}[✓] Login: OK${NC}"
else
    echo -e "  ${YELLOW}[!] Login fallo — revisa ADMIN_PASSWORD en backend/.env${NC}"
fi

# ─── Summary ───
echo ""
echo -e "${CYAN}${BOLD}"
echo "=========================================="
echo "  Proyecto iniciado correctamente"
echo "=========================================="
echo -e "${NC}"
echo -e "  ${BOLD}Frontend:${NC}  ${GREEN}http://localhost:$FRONTEND_PORT${NC}"
echo -e "  ${BOLD}Backend:${NC}   ${GREEN}http://localhost:$BACKEND_PORT${NC}"
echo -e "  ${BOLD}Health:${NC}    ${GREEN}http://localhost:$BACKEND_PORT/health${NC}"
echo -e "  ${BOLD}Login:${NC}     ${ADMIN_USER} / ${ADMIN_PASS}"
echo ""
echo -e "  ${YELLOW}Presiona Ctrl+C para detener todo${NC}"
echo -e "${CYAN}==========================================${NC}"
echo ""

wait
