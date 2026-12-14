-- Schema Principal do LogiHeart
--=====================================================================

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

-- 4. Rotas Vigiadas (Controlado pelos botões de Notificação no HTML e lido pelo Go)
CREATE TABLE route_watches (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    conversation_id INTEGER REFERENCES conversations(id) ON DELETE SET NULL,
    origin_name VARCHAR(255) NOT NULL,
    origin_lat DOUBLE PRECISION NOT NULL,
    origin_lng DOUBLE PRECISION NOT NULL,
    destination_name VARCHAR(255) NOT NULL,
    destination_lat DOUBLE PRECISION NOT NULL,
    destination_lng DOUBLE PRECISION NOT NULL,
    -- Preferências clicáveis pelo usuário no front-end
    notify_traffic BOOLEAN NOT NULL DEFAULT TRUE,
    notify_weather BOOLEAN NOT NULL DEFAULT TRUE,
    notify_accidents BOOLEAN NOT NULL DEFAULT TRUE,
    -- Controle de execução e anti-spam (mesma lógica do SitePulse)
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    current_status VARCHAR(20) NOT NULL DEFAULT 'normal'
        CHECK (current_status IN ('normal', 'warning', 'critical')),
    interval_seconds INTEGER NOT NULL DEFAULT 120,
    next_check_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 5. Ocorrências na Estrada (Base de Acidentes, Interdições e Tráfego para o Agente e o Go)
CREATE TABLE road_incidents (
    id SERIAL PRIMARY KEY,
    highway VARCHAR(100) NOT NULL, -- Ex: 'BR-116 (Via Dutra)', 'SP-150 (Via Anchieta)'
    description TEXT NOT NULL,
    incident_type VARCHAR(30) NOT NULL CHECK (incident_type IN ('accident', 'traffic', 'roadblock', 'weather')),
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('warning', 'critical')),
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    reported_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP WITH TIME ZONE
);

-- 6. Histórico de Alertas Disparados nas Rotas (Reaproveita o conceito de incidents do SitePulse)
CREATE TABLE route_alerts (
    id SERIAL PRIMARY KEY,
    watch_id INTEGER NOT NULL REFERENCES route_watches(id) ON DELETE CASCADE,
    alert_type VARCHAR(30) NOT NULL CHECK (alert_type IN ('traffic', 'weather', 'accident')),
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('warning', 'critical')),
    message TEXT NOT NULL,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP WITH TIME ZONE
);

-- 7. Canais de Notificação do Usuário (Reaproveitado diretamente do SitePulse)
CREATE TABLE notification_channels (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type VARCHAR(50) NOT NULL CHECK (type IN ('web_push', 'discord', 'email', 'webhook', 'telegram')),
    target TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================================
-- ÍNDICES DE PERFORMANCE (Otimização para o Chat e para o Motor em Go)
-- =====================================================================

-- 1. Acelera a busca da fila de rotas ativas que já passaram da hora de checar no Go
CREATE INDEX idx_route_watches_next_check
ON route_watches (next_check_at ASC)
WHERE is_active = TRUE;

-- 2. Acelera a busca de alertas ainda abertos (anti-spam)
CREATE INDEX idx_route_alerts_open
ON route_alerts (watch_id)
WHERE resolved_at IS NULL;

-- 3. Acelera o carregamento da barra lateral de conversas do usuário
CREATE INDEX idx_conversations_user_time
ON conversations (user_id, updated_at DESC);

-- 4. Acelera o carregamento das mensagens ao abrir uma conversa no histórico
CREATE INDEX idx_messages_conversation_time
ON messages (conversation_id, created_at ASC);

-- 5. Acelera a consulta de acidentes/ocorrências ativas nas rodovias
CREATE INDEX idx_road_incidents_active
ON road_incidents (highway)
WHERE is_active = TRUE;