from fastapi import FastAPI
from routers import managers, projects, rules, webhooks

app = FastAPI(
    title="MR Analyzer API",
    description="API para análise de Pull Requests com IA + Supabase",
    version="1.0.0",
)

app.include_router(managers.router)
app.include_router(projects.router)
app.include_router(rules.router)
app.include_router(webhooks.router)


@app.get("/")
def root():
    return {"status": "online", "message": "MR Analyzer API funcionando!"}
