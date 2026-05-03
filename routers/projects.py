from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel
from database import get_connection
from auth import decode_token

router = APIRouter(prefix="/projects", tags=["Projetos"])


class ProjectInput(BaseModel):
    git_id: int
    full_name: str


def get_manager_id(authorization: str) -> int:
    try:
        token = authorization.split(" ")[1]
        payload = decode_token(token)
        return int(payload["sub"])
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido")


@router.get("")
def list_projects(authorization: str = Header(...)):
    manager_id = get_manager_id(authorization)
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT * FROM project WHERE manager_id = %s", (manager_id,))
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


@router.post("")
def create_project(data: ProjectInput, authorization: str = Header(...)):
    manager_id = get_manager_id(authorization)
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO project (manager_id, git_id, full_name) VALUES (%s, %s, %s) RETURNING *",
            (manager_id, data.git_id, data.full_name),
        )
        project = cur.fetchone()
        conn.commit()
        return project
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cur.close()
        conn.close()


@router.delete("/{project_id}")
def delete_project(project_id: int, authorization: str = Header(...)):
    manager_id = get_manager_id(authorization)
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "DELETE FROM project WHERE project_id = %s AND manager_id = %s RETURNING project_id",
            (project_id, manager_id),
        )
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Projeto não encontrado")
        conn.commit()
        return {"message": "Projeto removido"}
    finally:
        cur.close()
        conn.close()
