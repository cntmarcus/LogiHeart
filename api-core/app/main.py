from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from app.routers import onboarding

app = FastAPI(title="LogiHeart API", version="1.0.0")

@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "logiheart-api-core"}

@app.get("/")
def inicio():
    return RedirectResponse(url="/login")

app.include_router(onboarding.router)