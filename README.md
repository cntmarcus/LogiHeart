# 🚛 LogiHeart

> **Status do Projeto:** 🚧 Em desenvolvimento ativo (Fases 1 e 2 concluídas — Fundação, Autenticação e Histórico de Viagens).

O **LogiHeart** é uma plataforma SaaS voltada para logística e transporte rodoviário de longa distância. O objetivo é ser um copiloto inteligente para caminhoneiros: através de um chat natural, o motorista poderá consultar rotas, distância, tempo estimado, condições climáticas, tráfego e ocorrências na via em uma única pergunta, visualizando o trajeto no mapa e ativando alertas em tempo real com um clique.

---

## 🎯 O que o projeto vai resolver

Motoristas de carga precisam checar vários aplicativos diferentes antes e durante uma viagem (mapas, previsão do tempo, boletins de trânsito e acidentes). O LogiHeart centraliza tudo isso em uma única interface conversacional baseada em **arquitetura de custo zero**, combinando um agente de IA com APIs públicas e um motor de monitoramento concorrente.

---

## 🗺️ Roadmap e Progresso Atual

### ✅ Fase 1: Fundação e Banco de Dados *(Concluído)*
- Estruturação do repositório em microsserviços (`api-core`, `monitoring-engine`, `notification-worker`).
- Orquestração de infraestrutura com **Docker Compose** (PostgreSQL 16 + Redis 7).
- Modelagem relacional completa em `database/schema.sql` (`users`, `conversations`, `messages`, `route_watches`, `road_incidents`, `route_alerts`, `notification_channels`) com suporte a índices parciais e dados espaciais/JSONB.
- Endpoint de verificação de saúde (`/health`) no FastAPI.

### ✅ Fase 2: Acesso e Histórico de Conversas *(Concluído)*
- Sistema de cadastro (`POST /register`) e autenticação (`POST /login`) com hash de senhas via **bcrypt** e sessões seguras via **JWT em cookies `HttpOnly`**.
- Telas de acesso (`login.html` e `register.html`) com identidade visual **LogiHeart**.
- CRUD completo de conversas/viagens (`GET /conversations`, `POST /conversations`, `GET /conversations/{id}`) com isolamento de dados por usuário (`user_id`).
- Interface inicial do painel com barra lateral esquerda (`+ Nova Viagem` e histórico de consultas antigas).

### 🔜 Fase 3: Agente Custo Zero + Múltiplas APIs *(Próximo passo)*
- Integração com LLM gratuito (Gemini API Free Tier / Groq / Ollama) com suporte a *Tool Calling*.
- Criação das ferramentas de consulta simultânea (`asyncio.gather`):
  - **Geocodificação:** Nominatim (OpenStreetMap).
  - **Rotas, Distância e Tempo:** OSRM.
  - **Clima na Rota:** Open-Meteo.
  - **Tráfego e Acidentes:** Consulta interna na tabela `road_incidents`.

### 📅 Fase 4: Mapa Visual e Chat Interativo *(Planejado)*
- Envio assíncrono de mensagens no chat central.
- Renderização do trajeto com **Leaflet.js + OpenStreetMap** (pinos de origem/destino, polilinha da rota, km e tempo estimado).
- Persistência do estado do mapa (`map_data` em JSONB) para restaurar a visualização ao abrir viagens antigas.

### 📅 Fase 5: Monitoramento e Alertas em Tempo Real *(Planejado)*
- Switches no painel para ativar alertas de trânsito, clima severo e acidentes (`route_watches`).
- Motor concorrente em **Go** (`pgxpool` + Goroutines) para vigiar apenas rotas com monitoramento ativo.
- Fila de eventos com **Redis Pub/Sub** e entrega de alertas assíncronos via **Python Worker** (SSE na tela, e-mail ou webhook).

---

## 🏗️ Arquitetura do Sistema

```text
logiheart/
├── api-core/                  # API web, Auth, Histórico de Chat, Mapa e Agente IA (Python + FastAPI)
│   ├── app/
│   │   ├── core/              # Configurações, conexão DB/Redis e segurança (JWT/Bcrypt)
│   │   ├── models/            # Modelos ORM (SQLAlchemy)
│   │   ├── repositories/      # Camada de acesso a dados isolada por usuário
│   │   ├── routers/           # Rotas HTTP (Auth, Conversations, Dashboard)
│   │   ├── services/          # Regras de negócio e orquestração (em breve: Agente IA)
│   │   ├── tools/             # Ferramentas/APIs externas lidas pelo agente (em breve)
│   │   ├── templates/         # Interfaces web (Jinja2)
│   │   └── main.py            # Ponto de entrada da API
│   ├── Dockerfile
│   └── requirements.txt
├── database/
│   └── schema.sql             # Estrutura relacional e índices do PostgreSQL
├── monitoring-engine/         # [Em construção] Motor concorrente em Go para vigiar rotas ativas
├── notification-worker/       # [Em construção] Worker Python para envio de alertas via Redis Pub/Sub
├── .env.example
├── docker-compose.yml
└── README.md
```

---

## ⚙️ Stack Tecnológica

- **Backend & Web:** Python 3.11+, FastAPI, SQLAlchemy, Jinja2, Pydantic
- **Autenticação:** JWT (`HttpOnly` Cookies) + Passlib/Bcrypt
- **Motor Concorrente *(Fase 5)*:** Go (`pgxpool`, Goroutines, `time.Ticker`)
- **Banco de Dados & Mensageria:** PostgreSQL 16 + Redis 7
- **Infraestrutura:** Docker & Docker Compose
- **Integrações Planejadas (Custo Zero):** Google Gemini / Groq, OSRM, Nominatim, Open-Meteo, Leaflet.js

---

## 🚀 Como rodar o projeto localmente (Estado Atual)

### Pré-requisitos
- [Docker](https://docker.com) e [Docker Compose](https://docker.com) instalados.

### Passo a passo

1. **Clone o repositório:**
   ```bash
   git clone https://github.com
   cd logiheart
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

---

## 📄 Licença

Este projeto está sob a licença definida no arquivo [LICENSE](LICENSE).
