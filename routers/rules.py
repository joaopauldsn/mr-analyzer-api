from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel
from typing import Optional
from database import get_connection
from auth import decode_token

router = APIRouter(prefix="/rules", tags=["Regras"])


class RuleInput(BaseModel):
    name: str
    description: str
    risk_level: int  # 1 a 100


class RuleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    risk_level: Optional[int] = None
    is_active: Optional[bool] = None


def get_manager_id(authorization: str) -> int:
    try:
        token = authorization.split(" ")[1]
        payload = decode_token(token)
        return int(payload["sub"])
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido")


@router.get("")
def list_rules():
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT * FROM business_rules ORDER BY created_at DESC")
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


@router.post("")
def create_rule(data: RuleInput, authorization: str = Header(...)):
    get_manager_id(authorization)  # valida autenticação
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO business_rules (name, description, risk_level) VALUES (%s, %s, %s) RETURNING *",
            (data.name, data.description, data.risk_level),
        )
        rule = cur.fetchone()
        conn.commit()
        return rule
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cur.close()
        conn.close()


@router.put("/{rule_id}")
def update_rule(rule_id: int, data: RuleUpdate, authorization: str = Header(...)):
    get_manager_id(authorization)
    conn = get_connection()
    cur = conn.cursor()
    try:
        fields = {k: v for k, v in data.dict().items() if v is not None}
        if not fields:
            raise HTTPException(status_code=400, detail="Nenhum campo para atualizar")

        set_clause = ", ".join([f"{k} = %s" for k in fields.keys()])
        values = list(fields.values()) + [rule_id]

        cur.execute(
            f"UPDATE business_rules SET {set_clause}, updated_at = NOW() WHERE rule_id = %s RETURNING *",
            values,
        )
        rule = cur.fetchone()
        if not rule:
            raise HTTPException(status_code=404, detail="Regra não encontrada")
        conn.commit()
        return rule
    finally:
        cur.close()
        conn.close()


@router.delete("/{rule_id}")
def delete_rule(rule_id: int, authorization: str = Header(...)):
    get_manager_id(authorization)
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM business_rules WHERE rule_id = %s RETURNING rule_id", (rule_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Regra não encontrada")
        conn.commit()
        return {"message": "Regra removida"}
    finally:
        cur.close()
        conn.close()


@router.post("/link/{project_id}/{rule_id}")
def link_rule_to_project(project_id: int, rule_id: int, authorization: str = Header(...)):
    get_manager_id(authorization)
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO project_business_rules (project_id, rule_id) VALUES (%s, %s) ON CONFLICT DO NOTHING RETURNING *",
            (project_id, rule_id),
        )
        conn.commit()
        return {"message": "Regra vinculada ao projeto"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        cur.close()
        conn.close()
