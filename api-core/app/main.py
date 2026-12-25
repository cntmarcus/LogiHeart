from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from app.routers import onboarding
from app.routers import onboarding, dashboard

app = FastAPI(title="LogiHeart API", version="1.0.0")

# Deixe apenas UMA rota "/" (mude para "/docs" se preferir abrir a documentação direto)
@app.get("/", include_in_schema=False)
def inicio():
    return RedirectResponse(url="/login")

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "logiheart-api-core"}

app.include_router(onboarding.router)
app.include_router(dashboard.router)
