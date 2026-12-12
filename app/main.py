from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr

app = FastAPI()

# CORS — обязательно, если HTML открывается не с того же origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

users_db: dict[str, dict] = {}

class RegisterData(BaseModel):
    username: str
    email: EmailStr
    password: str

@app.post("/api/register", status_code = 201)
async def register(data: RegisterData):
    if data.username in users_db:
        raise HTTPException(status_code=400, detail="Пользователь с таким именем уже существует")
    if any(u["email"] == data.email for u in users_db.values()):
        raise HTTPException(status_code=400, detail="Пользователь с таким email уже существует")

    users_db[data.username] = {
        "username": data.username,
        "email": data.email,
        "password": data.password,
    }
    return {"message": "Регистрация успешна!", "user": data.username}