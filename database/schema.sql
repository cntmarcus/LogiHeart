
-- =====================================================================
-- Schema Principal do LogiHeart
-- =====================================================================

-- 1. Usuários / Caminhoneiros (Cadastro e Login)
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. Conversas (Barra Lateral de Histórico de Chats)
CREATE TABLE conversations (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL DEFAULT 'Nova Viagem',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 3. Mensagens do Chat (Perguntas, Respostas do Agente e Dados do Mapa)
CREATE TABLE messages (
    id BIGSERIAL PRIMARY KEY,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    sender VARCHAR(20) NOT NULL CHECK (sender IN ('user', 'assistant')),
    content TEXT NOT NULL,
    -- Guarda coordenadas, distância, tempo e polyline da rota para redesenhar o mapa no histórico
    map_data JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 4. Monitoramento de Região / Rotas (Lido pelo motor em Go com trava anti-spam)
CREATE TABLE route_watches (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    conversation_id INTEGER REFERENCES conversations(id) ON DELETE SET NULL,
    -- Ponto base / Cidade do motorista + Raio de vigília
    origin_name VARCHAR(255) NOT NULL,
    origin_lat DOUBLE PRECISION NOT NULL,
    origin_lng DOUBLE PRECISION NOT NULL,
    radius_km INTEGER NOT NULL DEFAULT 50 CHECK (radius_km > 0),
    -- Destino opcional (caso queira vigiar uma rota específica além do raio)
    destination_name VARCHAR(255),
    destination_lat DOUBLE PRECISION,
    destination_lng DOUBLE PRECISION,
    -- Preferências clicáveis pelo usuário no front-end (apenas Clima e Acidentes)
    notify_weather BOOLEAN NOT NULL DEFAULT TRUE,
    notify_accidents BOOLEAN NOT NULL DEFAULT TRUE,
    -- Controle de execução e detecção de mudança de estado (Anti-Spam)
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    current_status VARCHAR(20) NOT NULL DEFAULT 'normal'
        CHECK (current_status IN ('normal', 'warning', 'critical')),
    interval_seconds INTEGER NOT NULL DEFAULT 300,
    next_check_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 5. Ocorrências na Estrada (Base de Acidentes, Interdições e Clima para o Agente e o Go)
CREATE TABLE road_incidents (
    id SERIAL PRIMARY KEY,
    highway VARCHAR(100) NOT NULL, -- Ex: 'BR-116 (Via Dutra)', 'SP-150 (Via Anchieta)'
    description TEXT NOT NULL,
    incident_type VARCHAR(30) NOT NULL CHECK (incident_type IN ('accident', 'roadblock', 'weather')),
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('warning', 'critical')),
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    reported_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP WITH TIME ZONE
);

-- 6. Histórico de Alertas Disparados (Apenas Clima e Acidentes)
CREATE TABLE route_alerts (
    id SERIAL PRIMARY KEY,
    watch_id INTEGER NOT NULL REFERENCES route_watches(id) ON DELETE CASCADE,
    alert_type VARCHAR(30) NOT NULL CHECK (alert_type IN ('weather', 'accident')),
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('warning', 'critical')),
    message TEXT NOT NULL,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP WITH TIME ZONE
);

-- 7. Canais de Notificação do Usuário
CREATE TABLE notification_channels (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type VARCHAR(50) NOT NULL CHECK (type IN ('web_push', 'discord', 'email', 'webhook', 'telegram')),
    target TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 8. Estatísticas Históricas da PRF (Dimensão Temporal: Dia, Mês e Ano)
CREATE TABLE IF NOT EXISTS prf_accident_stats (
    id SERIAL PRIMARY KEY,
    incident_date DATE NOT NULL,
    year INTEGER NOT NULL CHECK (year >= 2000 AND year <= 2100),
    month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name VARCHAR(20) NOT NULL,
    day INTEGER NOT NULL CHECK (day BETWEEN 1 AND 31),
    day_of_week VARCHAR(20) NOT NULL,
    uf VARCHAR(2) NOT NULL,
    highway VARCHAR(20) NOT NULL,
    accident_type VARCHAR(100) NOT NULL DEFAULT 'Não informado',
    cause VARCHAR(150) NOT NULL DEFAULT 'Não informada',
    total_accidents INTEGER NOT NULL DEFAULT 1 CHECK (total_accidents >= 0),
    total_deaths INTEGER NOT NULL DEFAULT 0 CHECK (total_deaths >= 0),
    total_injured INTEGER NOT NULL DEFAULT 0 CHECK (total_injured >= 0),
    imported_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_prf_stats_daily_slice UNIQUE (incident_date, uf, highway, accident_type, cause)
);

-- =====================================================================
-- ÍNDICES DE PERFORMANCE
-- =====================================================================

CREATE INDEX IF NOT EXISTS idx_prf_stats_year_month_br
ON prf_accident_stats (year, month, highway);

CREATE INDEX IF NOT EXISTS idx_prf_stats_date_br
ON prf_accident_stats (incident_date, highway);

CREATE INDEX IF NOT EXISTS idx_prf_stats_uf_year_month
ON prf_accident_stats (uf, year, month);

CREATE INDEX idx_route_watches_next_check
ON route_watches (next_check_at ASC)
WHERE is_active = TRUE;

CREATE INDEX idx_route_alerts_open
ON route_alerts (watch_id)
WHERE resolved_at IS NULL;

CREATE INDEX idx_conversations_user_time
ON conversations (user_id, updated_at DESC);

CREATE INDEX idx_messages_conversation_time
ON messages (conversation_id, created_at ASC);

CREATE INDEX idx_road_incidents_active
ON road_incidents (highway)
WHERE is_active = TRUE;
