
from fastapi import FastAPI

from app.routers.sentiment import router as sentiment_router


app = FastAPI(
    title="Madani Fried Chicken AI Service",
    description="AI Service untuk chatbot Madani Fried Chicken",
    version="0.1.0",
)


@app.get("/")
def root():
    return {"message": "MFC AI Service is running"}


app.include_router(sentiment_router)
