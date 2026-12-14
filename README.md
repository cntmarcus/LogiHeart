




logiheart/
├── api-core/                  # API web, Auth, Histórico de Chat, Mapa e Agente IA (Python + FastAPI)
│   ├── app/
│   │   ├── core/              # Configurações (BaseSettings), banco, Redis e JWT/Bcrypt
│   │   ├── models/            # Modelos ORM (User, Conversation, Message, RouteWatch, RoadIncident)
│   │   ├── repositories/      # Consultas isoladas por user_id
│   │   ├── routers/           # Endpoints HTTP (Auth, Conversations, Chat, Watches, Dashboard)
│   │   ├── services/          # Regras de negócio e orquestração do Agente IA (agent_service.py)
│   │   ├── tools/             # Ferramentas/APIs gratuitas lidas pelo agente (rota, clima, acidentes)
│   │   ├── templates/         # Interface web (login.html, register.html, dashboard.html)
│   │   └── main.py            # Inicialização da API
│   ├── Dockerfile
│   └── requirements.txt
├── database/                  # Estrutura relacional e índices parciais
│   └── schema.sql
├── monitoring-engine/         # Motor concorrente em Go para vigiar rotas ativas
│   ├── cmd/
│   │   └── engine/
│   │       └── main.go        # Agendador, worker concorrente, clima/trânsito e Redis Publisher
│   ├── Dockerfile
│   ├── go.mod
│   └── go.sum
├── notification-worker/       # Worker de notificações assíncronas (Python)
│   ├── app/
│   │   └── main.py            # Subscriber Redis e envio de alertas (Tela/SSE, E-mail, Webhook)
│   ├── Dockerfile
│   └── requirements.txt
├── .env.example
├── .gitignore
├── docker-compose.yml
├── LICENSE
└── README.md



