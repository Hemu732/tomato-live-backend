
from fastapi import FastAPI

app = FastAPI(
    title="Tomato Live API",
    description="Order Dispatch and Live Tracking Backend",
    version="1.0.0"
)

@app.get("/")
def home():
    return {
        "message": "Welcome to Tomato Live Backend!",
        "status": "Running"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
