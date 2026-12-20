# 🚛 LogiHeart

> **Status do Projeto:** 🚧 Em desenvolvimento ativo.

O **LogiHeart** é uma plataforma SaaS voltada para logística e transporte rodoviário de longa distância. O objetivo é ser um copiloto inteligente para caminhoneiros: através de um chat natural, o motorista poderá consultar rotas, distância, tempo estimado, condições climáticas e o histórico de ocorrências nas principais BRs do Brasil em uma única pergunta, ativando alertas em tempo real com um clique.

---

## 🎯 O que o projeto resolve

Motoristas de carga precisam checar vários aplicativos diferentes antes e durante uma viagem (rotas, previsão do tempo, boletins de trânsito e acidentes). O LogiHeart centraliza tudo isso em uma única interface conversacional baseada em **arquitetura de custo zero**, combinando um agente de IA com APIs públicas e um motor de monitoramento concorrente.

---

## ⚔️ Arquitetura & Divisão de Poderes (Python vs. Go)

```text
LOGIHEART (Microsserviços)
│
├── 🐍 PYTHON (api-core + notification-worker) — Cérebro, Dados & Interface
│   ├── 🌐 Web (Jinja2 SSR + Tailwind)
│   │   ├── login.html & register.html ──► Acesso seguro (JWT HttpOnly + bcrypt)
│   │   ├── dashboard.html ──────────────► Pulso atual (KPIs do mês mais recente)
│   │   ├── consultas_prf.html ──────────► Filtros -> Cards, Gráfico e Tabela dinâmicos
│   │   └── chat.html ───────────────────► Chat IA + Histórico de Consultas
│   │
│   ├── 🤖 Inteligência (CrewAI + Ollama)
│   │   ├── knowledge/apis_docs.md ──────► Regras de negócio e parâmetros das APIs
│   │   ├── tools/database_tools.py ─────► Consulta histórica no PostgreSQL
│   │   └── tools/api_tools.py ──────────► Aciona o Go para buscar dados externos
│   │
│   └── 🔔 Worker (notification-worker)
│       └── Escuta Redis Pub/Sub e envia alertas nos canais escolhidos pelo usuário
│
└── 🐹 GO (monitoring-engine) — Músculo, Rede & Vigília
    ├── ⚡ Via 1: Sob Demanda (Instantâneo / Sem Timer)
    │   └── Acionado pelo CrewAI/Ollama no Chat -> chama APIs e devolve JSON na hora
    │
    └── ⏱️ Via 2: Automático em Segundo Plano (Timer / 100% Opt-in)
        ├── Checa condições climáticas no raio da cidade base (route_watches)
        ├── Trava Anti-Spam: só avisa se mudar o estado (normal / warning / critical)
        └── Publica mudanças de estado no Redis Pub/Sub para o Worker
```

---

## 🔄 Fluxos de Execução

### 1. Pergunta no Chat (Tempo Real — Sem Timer)

```text
Motorista pergunta no chat.html ("Como está a rota e o clima de SP até Curitiba?")
       │
       ▼
🐍 CrewAI + Ollama lê knowledge/apis_docs.md e decide quais APIs chamar
       │
       ├──► 🐍 database_tools.py ──► Busca histórico em prf_accident_stats / road_weather_conditions
       │
       └──► 🐹 Go (Via Sob Demanda) ──► Chama em paralelo e devolve JSON fresco:
                                          • Nominatim (OpenStreetMap) -> Geocodificação
                                          • OSRM ---------------------> Distância (km) e tempo
                                          • Open-Meteo ---------------> Clima na rota (salvo no banco)
                                          │
                                          ▼
🐍 CrewAI + Ollama responde no Chat em texto direto e salva no PostgreSQL
```

### 2. Vigília Automática & Alertas Opcionais (Segundo Plano — Com Timer)

```text
1. ⏱️ Loop do Go (pgxpool + Goroutines) bate o timer (só onde is_active = TRUE no route_watches)
       │
       ▼
2. 🌦️ Go consulta Open-Meteo (clima no raio da cidade base)
       │
       ▼
3. 🚦 Go classifica o clima atual (normal / warning / critical)
   └── Compara com current_status salvo no Postgres:
         ├── Não mudou ──► Silêncio total (encerra aqui)
         └── Mudou ──────► Segue para o passo 4!
               │
               ▼
4. 🤖 Go chama o Ollama (POST http://ollama:11434/api/generate)
   • Manda o nível (warning/critical) + dados do clima
   • Ollama devolve a mensagem personalizada em ~2s
   • (Se o Ollama demorar > 5s, o Go usa uma frase padrão de segurança)
               │
               ▼
5. 📨 Go salva no Postgres (route_alerts) e publica no Redis Pub/Sub
       │
       ▼
6. 🔔 notification-worker (Python) pega a mensagem pronta e envia nos canais ativos
```

---

## 🗄️ Estrutura do Banco de Dados (`database/schema.sql`)

O projeto utiliza **PostgreSQL 16** dividido em 8 tabelas principais com índices otimizados para consultas temporais e vigília concorrente:

| Tabela | Responsabilidade | Principais Colunas |
| :--- | :--- | :--- |
| **`users`** | Cadastro e autenticação dos motoristas | `id`, `name`, `email`, `password_hash`, `created_at` |
| **`conversations`** | Sessões de conversa na barra lateral do chat | `id`, `user_id`, `title`, `created_at`, `updated_at` |
| **`messages`** | Histórico de perguntas do motorista e respostas da IA | `id`, `conversation_id`, `sender` (`user`/`assistant`), `content`, `created_at` |
| **`route_watches`** | Regras de vigília por raio/rota lidas pelo motor em Go | `id`, `user_id`, `origin_name`, `origin_lat/lng`, `radius_km`, `destination_*`, `notify_weather`, `is_active`, `current_status`, `next_check_at` |
| **`road_weather_conditions`** | Condições climáticas consultadas e monitoradas nas rodovias | `id`, `highway`, `description`, `condition_type`, `severity`, `lat`, `lng`, `is_active` |
| **`route_alerts`** | Histórico de alertas disparados na mudança de estado | `id`, `watch_id`, `alert_type`, `severity`, `message`, `started_at`, `resolved_at` |
| **`notification_channels`** | Canais de entrega escolhidos pelo motorista | `id`, `user_id`, `type` (`web_push`, `discord`, `email`, `webhook`, `telegram`), `target`, `is_active` |
| **`prf_accident_stats`** | Base histórica da PRF com dimensão temporal (dia/mês/ano) | `incident_date`, `year`, `month`, `uf`, `highway`, `accident_type`, `cause`, `total_accidents`, `total_deaths`, `total_injured` |

---

## 📁 Estrutura do Repositório

```text
LogiHeart/
├── api-core/
│   ├── app/
│   │   ├── core/          # database.py, security.py (JWT + bcrypt)
│   │   ├── crew_ai/       # crew.py, config/, knowledge/apis_docs.md, tools/
│   │   ├── models/        # models.py (SQLAlchemy)
│   │   ├── repositories/  # Queries isoladas no banco
│   │   ├── routers/       # onboarding.py, dashboard.py, chat.py
│   │   ├── services/      # dashboard_service.py, prf_sync_service.py, ai_service.py
│   │   ├── templates/     # base.html, login.html, register.html, dashboard.html, consultas_prf.html, chat.html
│   │   ├── tools/         # calculator_tools.py
│   │   └── main.py        # Ponto de entrada FastAPI
│   ├── Dockerfile
│   └── requirements.txt
├── monitoring-engine/
│   ├── cmd/engine/main.go # Motor concorrente em Go (Sob Demanda + Vigília)
│   ├── Dockerfile
│   └── go.mod
├── notification-worker/
│   ├── app/main.py        # Consumidor Redis Pub/Sub e disparador de alertas
│   ├── Dockerfile
│   └── requirements.txt
├── database/
│   └── schema.sql         # Tabelas PostgreSQL 16 e índices de performance
└── docker-compose.yml     # Orquestração dos serviços (PostgreSQL 16 + Redis 7 + Apps)
```

---

## ⚙️ Stack Tecnológica

- **Backend & Web:** Python 3.11+, FastAPI, SQLAlchemy, Jinja2 (SSR), Tailwind CSS, Pydantic
- **Orquestração Multi-Agentes (IA):** CrewAI + Ollama (100% local / custo zero) com RAG (`knowledge/apis_docs.md`)
- **Autenticação:** JWT (HttpOnly Cookies) + Passlib/Bcrypt
- **Motor Concorrente & Executor:** Go (`pgxpool`, *Goroutines*, `time.Ticker` para vigília automática + HTTP concorrente sob demanda)
- **Worker de Notificações:** Python + Redis Pub/Sub (entrega opcional via E-mail, Telegram, Discord, Webhook ou Tela)
- **Banco de Dados & Mensageria:** PostgreSQL 16 + Redis 7
- **Infraestrutura:** Docker & Docker Compose
- **Integrações (Custo Zero):** OSRM, Nominatim (OpenStreetMap), Open-Meteo e Dados Abertos PRF

---

## 🗺️ Roadmap e Progresso Atual

- [x] **Fase 1 — Fundação e Banco de Dados:** Estrutura de microsserviços, Docker Compose (PostgreSQL 16 + Redis 7), `database/schema.sql`, `models.py` e endpoint `/health`.
- [x] **Fase 2 — Acesso, Templates e Histórico:** Autenticação (`bcrypt` + JWT em cookies `HttpOnly`), CRUD de conversas/viagens e estrutura dos 6 templates Jinja2.
- [ ] **Fase 3 — Agente Custo Zero + Motor Go:** Integração CrewAI + Ollama (`apis_docs.md`) acionando o Go sob demanda para Nominatim, OSRM, Open-Meteo e consultas no banco.
- [ ] **Fase 4 — Chat Interativo e Boletim da Rota:** Envio de perguntas no chat com exibição estruturada de distância, tempo estimado, clima e estatísticas da PRF + persistência no PostgreSQL.
- [ ] **Fase 5 — Monitoramento e Alertas Opcionais:** Configuração de raio/canais pelo usuário (`route_watches` + `notification_channels`), loop de mudança de estado em Go + Redis Pub/Sub + `notification-worker`.

---

## 🚀 Execução

> 🚧 **Em desenvolvimento:** As instruções de instalação e execução serão adicionadas após a conclusão das próximas fases.

---

## 📄 Licença

Este projeto está sob a licença **MIT**. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.
