# 🚛 LogiHeart

<<<<<<< HEAD
> Status do Projeto: 🚧 Em desenvolvimento ativo.
=======
> **Status do Projeto:** 🚧 Em desenvolvimento ativo 
>>>>>>> 45fdd10 (chore: reestruturacao do banco, templates Jinja2, setup do Ollama/CrewAI e organizacao dos arquivos)

O **LogiHeart** é uma plataforma SaaS voltada para logística e transporte rodoviário de longa distância. O objetivo é ser um copiloto inteligente para caminhoneiros: através de um chat natural, o motorista poderá consultar rotas, distância, tempo estimado, condições climáticas e o histórico de ocorrências nas principais BRs do Brasil em uma única pergunta, visualizando o trajeto no mapa e ativando alertas em tempo real com um clique.

---

## 🎯 O que o projeto vai resolver

Motoristas de carga precisam checar vários aplicativos diferentes antes e durante uma viagem (mapas, previsão do tempo, boletins de trânsito e acidentes). O LogiHeart centraliza tudo isso em uma única interface conversacional baseada em **arquitetura de custo zero**, combinando um agente de IA com APIs públicas e um motor de monitoramento concorrente.

cat << 'EOF' > MAPA_MENTAL.md
# 🧠 Mapa Mental - Arquitetura Oficial LogiHeart

> **Visão:** Copiloto inteligente de custo zero para caminhoneiros e logística rodoviária, centralizando rotas, clima, ocorrências da PRF e alertas em tempo real em uma única plataforma.

---

## ⚔️ Arquitetura & Divisão de Poderes (Python vs. Go)

```text
<<<<<<< HEAD
LogiHeart/
├── api-core/                  # API web, Auth, Histórico de Chat, Mapa e Agente IA (Python + FastAPI)
=======
LOGIHEART (Microsserviços)
│
├── 🐍 PYTHON (api-core + notification-worker) — Cérebro, Dados & Interface
│   ├── 🌐 Web (Jinja2 SSR + Tailwind)
│   │   ├── login.html & register.html ──► Acesso seguro (JWT HttpOnly + bcrypt)
│   │   ├── dashboard.html ──────────────► Pulso atual (KPIs do mês mais recente)
│   │   ├── consultas_prf.html ──────────► Filtros -> Cards, Gráfico e Tabela dinâmicos
│   │   └── chat.html ───────────────────► Chat IA + Histórico + Mapa Leaflet.js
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
        ├── Checa Clima e Acidentes no raio da cidade base (route_watches)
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
       ├──► 🐍 database_tools.py ──► Busca histórico em prf_accident_stats / road_incidents
       │
       └──► 🐹 Go (Via Sob Demanda) ──► Chama em paralelo e devolve JSON fresco:
                                          • Nominatim (OpenStreetMap) -> Geocodificação
                                          • OSRM ---------------------> Rota, km e tempo
                                          • Open-Meteo ---------------> Clima na rota
                                          │
                                          ▼
🐍 CrewAI + Ollama responde no Chat, salva map_data (JSONB) e desenha o mapa Leaflet.js
```

### 2. Vigília Automática & Alertas Opcionais (Segundo Plano — Com Timer)

```text
1. ⏱️ Loop do Go (pgxpool + Goroutines) Timer do Go bate (só onde is_active = TRUE no route_watches)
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
6. 🔔 notification-worker (Python) só pega a mensagem pronta e envia!

```



## 📁 Estrutura do Repositório

```text
LogiHeart/
├── api-core/
>>>>>>> 45fdd10 (chore: reestruturacao do banco, templates Jinja2, setup do Ollama/CrewAI e organizacao dos arquivos)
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
│   └── schema.sql         # Tabelas PostgreSQL 16 (users, conversations, messages, route_watches, etc.)
└── docker-compose.yml     # Orquestração dos serviços (PostgreSQL 16 + Redis 7 + Apps)
```

---

## ⚙️ Stack Tecnológica

* **Backend & Web:** Python 3.11+, FastAPI, SQLAlchemy, Jinja2 (SSR), Tailwind CSS, Pydantic
* **Orquestração Multi-Agentes (IA):** CrewAI + Ollama (100% local/custo zero) com RAG (`knowledge/apis_docs.md`)
* **Autenticação:** JWT (HttpOnly Cookies) + Passlib/Bcrypt
* **Motor Concorrente & Executor:** Go (`pgxpool`, *Goroutines*, `time.Ticker` para vigília automática + HTTP concorrente sob demanda)
* **Worker de Notificações:** Python + Redis Pub/Sub (entrega opcional via E-mail, Telegram, Discord, Webhook ou Tela)
* **Banco de Dados & Mensageria:** PostgreSQL 16 + Redis 7
* **Infraestrutura:** Docker & Docker Compose
* **Integrações Planejadas (Custo Zero):** OSRM, Nominatim (OpenStreetMap), Open-Meteo, Dados Abertos PRF e Leaflet.js

---

## 🗺️ Roadmap e Progresso Atual

<<<<<<< HEAD
### Pré-requisitos
- [Docker](https://docker.com) e [Docker Compose](https://docker.com) instalados.

### Passo a passo

1. **Clone o repositório:**
   ```bash
   git clone https://github.com/cntmarcus/LogiHeart
   cd  LogiHeart
   ```

2. **Configure as variáveis de ambiente:**
   ```bash
   cp .env.example .env
   ```
   *(Ajuste as credenciais do banco e a `SECRET_KEY` do JWT no arquivo `.env` se desejar).*

3. **Suba os containers:**
   ```bash
   docker compose up -d --build
   ```

4. **Acesse a aplicação:**
   - **Interface Web (Login / Cadastro):** `http://localhost:8000/login`
   - **Documentação da API (Swagger):** `http://localhost:8000/docs`
   - **Health Check:** `http://localhost:8000/health`
=======
* [x] **Fase 1 — Fundação e Banco de Dados:** Estrutura de microsserviços, Docker Compose (PostgreSQL 16 + Redis 7), `database/schema.sql`, `models.py` e endpoint `/health`.
* [x] **Fase 2 — Acesso, Templates e Histórico:** Autenticação (`bcrypt` + JWT em cookies `HttpOnly`), CRUD de conversas/viagens e estrutura dos 6 templates Jinja2.
* [ ] **Fase 3 — Agente Custo Zero + Motor Go:** Integração CrewAI + Ollama (`apis_docs.md`) acionando o Go sob demanda para Nominatim, OSRM, Open-Meteo e consultas no banco.
* [ ] **Fase 4 — Mapa Visual e Chat Interativo:** Envio assíncrono no chat e renderização de rotas com Leaflet.js + persistência de `map_data` em JSONB.
* [ ] **Fase 5 — Monitoramento e Alertas Opcionais:** Configuração de raio/canais pelo usuário (`route_watches` + `notification_channels`), loop de mudança de estado em Go + Redis Pub/Sub + `notification-worker`.
>>>>>>> 45fdd10 (chore: reestruturacao do banco, templates Jinja2, setup do Ollama/CrewAI e organizacao dos arquivos)

---



## 🚀 Como rodar o projeto localmente

> 🚧 **Em andamento:** A estrutura dos serviços, banco de dados (`schema.sql`), modelos e templates já está montada. O guia completo de execução será finalizado assim que as próximas fases de código forem concluídas.

