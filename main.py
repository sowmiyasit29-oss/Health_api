
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def home():
    return {"message": "Welcome to Health API"}

@app.get("/health")
def health():
    return {
        "status": "Healthy",
        "message": "Health API is working successfully"
    }
