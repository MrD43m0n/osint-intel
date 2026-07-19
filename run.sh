#!/usr/bin/env bash
set -e

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_PORT=8001
FRONTEND_PORT=3000
BACKEND_LOG="/tmp/backend.log"
FRONTEND_LOG="/tmp/frontend.log"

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
    kill $BACKEND_PID 2>/dev/null || true
    kill $FRONTEND_PID 2>/dev/null || true
    wait $BACKEND_PID 2>/dev/null || true
    wait $FRONTEND_PID 2>/dev/null || true
    echo -e "${GREEN}[✓] Servicios detenidos${NC}"
}
trap cleanup EXIT INT TERM

# ─── Helper Functions ───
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
ADMIN_PASSWORD=CAMBIAR_EN_PRODUCCION

NEWSAPI_API_KEY=
GNEWS_API_KEY=
EOF
        echo -e "${GREEN}[✓] backend/.env creado${NC}"
    fi

    if ! grep -q "^ENV=" "$env_file"; then
        echo -e "${YELLOW}[~] Agregando ENV=development a backend/.env...${NC}"
        echo "ENV=development" >> "$env_file"
    fi

    if ! grep -q "^JWT_SECRET=" "$env_file" || grep -q "^JWT_SECRET=\"\?$\"" "$env_file" 2>/dev/null; then
        local new_secret
        new_secret=$(python3 -c "import secrets; print(secrets.token_hex(32))")
        if grep -q "^JWT_SECRET=" "$env_file"; then
            sed -i "s/^JWT_SECRET=.*/JWT_SECRET=$new_secret/" "$env_file"
        else
            echo "JWT_SECRET=$new_secret" >> "$env_file"
        fi
        echo -e "${GREEN}[✓] JWT_SECRET generado en backend/.env${NC}"
    fi
}

get_docker_network() {
    local container=$1
    docker inspect "$container" --format '{{range $k, $_ := .NetworkSettings.Networks}}{{$k}}{{end}}' 2>/dev/null | head -1
}

# ─── 1. Verificar dependencias ───
echo -e "${BOLD}[1/7] Verificando dependencias...${NC}"
check_deps
echo -e "${GREEN}[✓] Dependencias basicas ok${NC}"

# ─── 2. Validar .env del backend ───
echo -e "${BOLD}[2/7] Configurando backend/.env...${NC}"
ensure_backend_env
echo -e "${GREEN}[✓] backend/.env listo${NC}"

# ─── 3. Infraestructura Docker ───
echo -e "${BOLD}[3/7] Infraestructura Docker...${NC}"
INFRA_IMAGES="postgres:15 redis:7 confluentinc/cp-zookeeper:7.5.0 confluentinc/cp-kafka:7.5.0"

# Pull images if missing
for img in $INFRA_IMAGES; do
    if ! docker image inspect "$img" &>/dev/null 2>&1; then
        echo -e "${YELLOW}[~] Descargando $img...${NC}"
        docker pull "$img" &>/dev/null
    fi
done

# Start infrastructure containers (except Kafka, handled separately due to docker network)
declare -A INFRA_SPECS
INFRA_SPECS["osint_db"]="postgres:15 -e POSTGRES_USER=osint -e POSTGRES_PASSWORD=osint -e POSTGRES_DB=osint_db -p 5433:5432"
INFRA_SPECS["osint_redis"]="redis:7 -p 6379:6379"
INFRA_SPECS["osint_zookeeper"]="confluentinc/cp-zookeeper:7.5.0 -e ZOOKEEPER_CLIENT_PORT=2181 -e ZOOKEEPER_TICK_TIME=2000 -p 2181:2181"

for name in osint_db osint_redis osint_zookeeper; do
    spec="${INFRA_SPECS[$name]}"
    img=$(echo "$spec" | awk '{print $1}')
    opts=$(echo "$spec" | cut -d' ' -f2-)
    if docker ps --format '{{.Names}}' 2>/dev/null | grep -q "^${name}$"; then
        echo -e "${GREEN}[✓] ${name} ya corriendo${NC}"
    elif docker ps -a --format '{{.Names}}' 2>/dev/null | grep -q "^${name}$"; then
        echo -e "${YELLOW}[~] Iniciando ${name} (existente)...${NC}"
        docker start ${name} &>/dev/null
    else
        echo -e "${YELLOW}[~] Creando ${name}...${NC}"
        docker run -d --name ${name} ${opts} ${img} 2>/dev/null || true
    fi
done

# Kafka needs to be on the same Docker network as Zookeeper
ZK_NETWORK=$(get_docker_network osint_zookeeper)
if [ -z "$ZK_NETWORK" ]; then
    echo -e "${RED}[✗] No se pudo detectar la red de osint_zookeeper${NC}"
    ZK_NETWORK="bridge"
fi

# Remove stale Kafka container if it exists (ensures clean state)
if docker ps -a --format '{{.Names}}' 2>/dev/null | grep -q "^osint_kafka$"; then
    echo -e "${YELLOW}[~] Eliminando Kafka existente (garantiza red correcta)...${NC}"
    docker rm -f osint_kafka &>/dev/null
fi

# Clean stale broker registrations from Zookeeper
echo -n "  Limpiando registros previos de Zookeeper..."
docker exec osint_zookeeper bash -c '
echo "deleteall /brokers" | zookeeper-shell localhost:2181 2>/dev/null || true
echo "deleteall /kafka" | zookeeper-shell localhost:2181 2>/dev/null || true
echo "deleteall /kafka-acme" | zookeeper-shell localhost:2181 2>/dev/null || true
echo "deleteall /kafka-events" | zookeeper-shell localhost:2181 2>/dev/null || true
' 2>/dev/null || true
echo -e " ${GREEN}ok${NC}"

echo -e "${YELLOW}[~] Creando osint_kafka en red '$ZK_NETWORK'...${NC}"
if ! docker run -d --name osint_kafka \
    --network "$ZK_NETWORK" \
    -e KAFKA_BROKER_ID=1 \
    -e KAFKA_ZOOKEEPER_CONNECT=osint_zookeeper:2181 \
    -e KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://osint_kafka:9093,PLAINTEXT_HOST://localhost:9092 \
    -e KAFKA_LISTENER_SECURITY_PROTOCOL_MAP=PLAINTEXT:PLAINTEXT,PLAINTEXT_HOST:PLAINTEXT \
    -e KAFKA_INTER_BROKER_LISTENER_NAME=PLAINTEXT \
    -e KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR=1 \
    -e KAFKA_AUTO_CREATE_TOPICS_ENABLE=true \
    -p 9092:9092 -p 9093:9093 \
    confluentinc/cp-kafka:7.5.0; then
    echo -e "${RED}[✗] Error creando Kafka${NC}"
    echo -e "  ${YELLOW}Verifica que los puertos 9092/9093 no esten ocupados y que la red '$ZK_NETWORK' exista${NC}"
fi

# ─── 4. Esperar a que los servicios esten listos ───
echo -e "${BOLD}[4/7] Esperando servicios...${NC}"

echo -n "  PostgreSQL..."
for i in $(seq 1 30); do
    if docker exec osint_db pg_isready -U osint -d osint_db &>/dev/null 2>&1; then
        echo -e " ${GREEN}listo${NC}"
        break
    fi
    if [ "$i" -eq 30 ]; then echo -e " ${RED}timeout${NC}"; else sleep 2; fi
done

echo -n "  Redis..."
for i in $(seq 1 15); do
    if docker exec osint_redis redis-cli ping 2>/dev/null | grep -q PONG; then
        echo -e " ${GREEN}listo${NC}"
        break
    fi
    if [ "$i" -eq 15 ]; then echo -e " ${RED}timeout${NC}"; else sleep 1; fi
done

echo -n "  Kafka..."
for i in $(seq 1 45); do
    if docker exec osint_kafka bash -c 'timeout 5 /usr/bin/kafka-topics --bootstrap-server localhost:9092 --list' &>/dev/null 2>&1; then
        echo -e " ${GREEN}listo${NC}"
        break
    fi
    if [ "$i" -eq 45 ]; then
        echo -e " ${RED}timeout${NC}"
        echo -e "  ${YELLOW}Log de Kafka:${NC}"
        docker logs osint_kafka 2>&1 | tail -10
    else
        sleep 2
    fi
done

echo -n "  Topics Kafka..."
for topic in raw-items nlp-results event-results risk-results alerts; do
    docker exec osint_kafka bash -c "timeout 10 /usr/bin/kafka-topics --bootstrap-server localhost:9092 --create --if-not-exists --topic '$topic' --partitions 3 --replication-factor 1" &>/dev/null || true
done
echo -e " ${GREEN}listos${NC}"

# ─── 5. Python backend ───
echo -e "${BOLD}[5/7] Backend Python...${NC}"
cd "$ROOT_DIR/backend"

if [ ! -d "venv" ]; then
    echo -e "${YELLOW}[~] Creando virtualenv...${NC}"
    python3 -m venv venv
fi

echo -n "  Instalando dependencias..."
./venv/bin/pip install -q -r requirements.txt 2>&1 | tail -0
echo -e " ${GREEN}ok${NC}"

if ! ./venv/bin/python -c "import spacy; spacy.load('es_core_news_sm')" &>/dev/null; then
    echo -e "${YELLOW}[~] Descargando modelo spaCy...${NC}"
    ./venv/bin/python -m spacy download es_core_news_sm
fi

# ─── 6. Frontend ───
echo -e "${BOLD}[6/7] Frontend...${NC}"
cd "$ROOT_DIR/frontend"

if [ ! -d "node_modules" ]; then
    echo -n "  Instalando dependencias..."
    npm install &>/dev/null
    echo -e " ${GREEN}ok${NC}"
else
    echo -e "${GREEN}[✓] node_modules existe${NC}"
fi

# ─── 7. Iniciar servicios ───
echo -e "${BOLD}[7/7] Iniciando servicios...${NC}"

kill_port $BACKEND_PORT
kill_port $FRONTEND_PORT

if docker ps --format '{{.Names}}' 2>/dev/null | grep -q "^osint_frontend$"; then
    echo -e "${YELLOW}[!] Deteniendo frontend Docker (para usar dev local)...${NC}"
    docker stop osint_frontend &>/dev/null || true
fi

# Backend
echo -n "  Backend (:$BACKEND_PORT)..."
cd "$ROOT_DIR/backend"
ENV=development \
DATABASE_URL=postgresql://osint:osint@localhost:5433/osint_db \
KAFKA_BOOTSTRAP_SERVERS=localhost:9092 \
REDIS_URL=redis://localhost:6379/0 \
INGESTION_ENABLED=false \
./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port $BACKEND_PORT --log-level warning &>$BACKEND_LOG &
BACKEND_PID=$!

BACKEND_OK=false
for i in $(seq 1 15); do
    if curl -s -o /dev/null -w "" http://localhost:$BACKEND_PORT/health 2>/dev/null; then
        echo -e " ${GREEN}listo${NC}"
        BACKEND_OK=true
        break
    fi
    if [ "$i" -eq 15 ]; then
        echo -e " ${RED}fallo${NC}"
        echo -e "  ${YELLOW}Log del backend:${NC}"
        cat "$BACKEND_LOG"
    fi
    sleep 2
done

# Frontend
echo -n "  Frontend (:$FRONTEND_PORT)..."
cd "$ROOT_DIR/frontend"
npm run dev -- --host 0.0.0.0 --port $FRONTEND_PORT &>$FRONTEND_LOG &
FRONTEND_PID=$!

sleep 5
if grep -oP "Local:\s+http://localhost:\K[0-9]+" "$FRONTEND_LOG" 2>/dev/null | head -1; then
    ACTUAL_PORT=$(grep -oP "Local:\s+http://localhost:\K[0-9]+" "$FRONTEND_LOG" | head -1)
    if [ -n "$ACTUAL_PORT" ]; then FRONTEND_PORT=$ACTUAL_PORT; fi
    echo -e " ${GREEN}http://localhost:$FRONTEND_PORT${NC}"
elif grep -i "error" "$FRONTEND_LOG" 2>/dev/null; then
    echo -e " ${RED}error${NC}"
    echo -e "  ${YELLOW}Log del frontend:${NC}"
    tail -20 "$FRONTEND_LOG"
else
    echo -e " ${GREEN}http://localhost:$FRONTEND_PORT${NC}"
fi

# ─── Verificacion post-arranque ───
echo ""
echo -e "${BOLD}[✓] Verificando la plataforma...${NC}"

# 1. Health check
if [ "$BACKEND_OK" = true ]; then
    echo -e "  ${GREEN}[✓] Backend health: OK${NC}"
else
    echo -e "  ${RED}[✗] Backend no responde${NC}"
fi

# 2. Test login
ADMIN_USER="${ADMIN_USERNAME:-admin}"
ADMIN_PASS="${ADMIN_PASSWORD:-admin/Qwerty.123}"
# Read from .env if not set by environment
if [ -z "${ADMIN_USERNAME:-}" ]; then
    ADMIN_USER=$(grep "^ADMIN_USERNAME=" "$ROOT_DIR/backend/.env" 2>/dev/null | cut -d= -f2)
    ADMIN_USER="${ADMIN_USER:-admin}"
fi
if [ -z "${ADMIN_PASSWORD:-}" ]; then
    ADMIN_PASS=$(grep "^ADMIN_PASSWORD=" "$ROOT_DIR/backend/.env" 2>/dev/null | cut -d= -f2)
    ADMIN_PASS="${ADMIN_PASS:-admin/Qwerty.123}"
fi

LOGIN_RESP=$(curl -s -X POST http://localhost:$BACKEND_PORT/auth/login \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"$ADMIN_USER\",\"password\":\"$ADMIN_PASS\"}" 2>/dev/null)

if echo "$LOGIN_RESP" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('access_token',''))" 2>/dev/null | grep -q .; then
    TOKEN=$(echo "$LOGIN_RESP" | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
    echo -e "  ${GREEN}[✓] Login: OK${NC}"

    # 3. Test API via proxy
    PROXY_RESP=$(curl -s http://localhost:$FRONTEND_PORT/api/c2/kpis \
        -H "Authorization: Bearer $TOKEN" 2>/dev/null)
    if echo "$PROXY_RESP" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('active_incidents',''))" 2>/dev/null | grep -q .; then
        echo -e "  ${GREEN}[✓] Proxy API: OK${NC}"
    else
        echo -e "  ${YELLOW}[!] Proxy API: respuesta inesperada${NC}"
        echo "$PROXY_RESP" | python3 -m json.tool 2>/dev/null || echo "$PROXY_RESP"
    fi
else
    echo -e "  ${YELLOW}[!] Login fallo — reseteando password del admin...${NC}"
    # Reset admin password to match .env
    python3 -c "
import bcrypt
pw = b'$ADMIN_PASS'
salt = bcrypt.gensalt(rounds=12)
print(bcrypt.hashpw(pw, salt).decode())
" > /tmp/reset_admin_hash.txt
    RESET_HASH=$(cat /tmp/reset_admin_hash.txt)
    docker exec -i osint_db psql -U osint -d osint_db 2>/dev/null <<-SQL
UPDATE users SET hashed_password='${RESET_HASH}' WHERE username='${ADMIN_USER}';
SQL
    echo -e "  ${GREEN}[✓] Password de admin reseteado. Prueba login de nuevo.${NC}"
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
