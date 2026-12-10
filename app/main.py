from fastapi import FastAPI

from app.api.routes import router as retail_router

app = FastAPI(
    title="Retail Intelligence API",
    version="1.0.0",
    description="A lightweight API for retail inventory and sales insights.",
)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "healthy"}


app.include_router(retail_router)