from fastapi import FastAPI
from app.endpoints import users, training, recommendation
from app.db.database import Base, engine

app = FastAPI(title="RunSafeAI API")

# Create tables
Base.metadata.create_all(bind=engine)

# Routers
app.include_router(users.router, prefix="/users", tags=["Users"])
app.include_router(training.router, prefix="/training", tags=["Training"])
app.include_router(recommendation.router, prefix="/recommendation", tags=["Recommendation"])

@app.get("/")
def root():
    return {"message": "RunSafeAI Backend is running"}
