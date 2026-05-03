from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database import get_connection
from auth import hash_password, verify_password, create_token

router = APIRouter(prefix="/auth", tags=["Auth"])


class RegisterInput(BaseModel):
    name: str
    email: str
    password: str


class LoginInput(BaseModel):
    email: str
    password: str


@router.post("/register")
def register(data: RegisterInput):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT manager_id FROM managers WHERE email = %s", (data.email,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Email já cadastrado")

        hashed = hash_password(data.password)
        cur.execute(
            "INSERT INTO managers (name, email, password_hash) VALUES (%s, %s, %s) RETURNING manager_id, name, email",
            (data.name, data.email, hashed),
        )
        manager = cur.fetchone()
        conn.commit()
        return {"message": "Gestor cadastrado!", "manager": manager}
    finally:
        cur.close()
        conn.close()


@router.post("/login")
def login(data: LoginInput):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT * FROM managers WHERE email = %s", (data.email,))
        manager = cur.fetchone()

        if not manager or not verify_password(data.password, manager["password_hash"]):
            raise HTTPException(status_code=401, detail="Email ou senha inválidos")

        token = create_token({"sub": str(manager["manager_id"]), "email": manager["email"]})
        return {"access_token": token, "token_type": "bearer"}
    finally:
        cur.close()
        conn.close()
