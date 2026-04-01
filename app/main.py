import uvicorn
from fastapi import FastAPI
from app.routers.assistant import router

app = FastAPI(title="Virtual Assistants API")
app.include_router(router)

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8082, reload=True)
