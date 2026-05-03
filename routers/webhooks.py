from fastapi import APIRouter, HTTPException, Request
from database import get_connection
import json

router = APIRouter(prefix="/webhook", tags=["Webhook"])


@router.post("/github")
async def github_webhook(request: Request):
    """Recebe eventos do GitHub (Pull Requests)."""
    payload = await request.json()
    event = request.headers.get("X-GitHub-Event", "unknown")

    # Identifica o repositório pelo git_id
    repo = payload.get("repository", {})
    git_id = repo.get("id")

    if not git_id:
        raise HTTPException(status_code=400, detail="Payload inválido: sem repository.id")

    conn = get_connection()
    cur = conn.cursor()

    try:
        # Busca o projeto pelo git_id
        cur.execute("SELECT project_id FROM project WHERE git_id = %s AND is_active = TRUE", (git_id,))
        project = cur.fetchone()

        status_code = 200 if project else 404

        # Salva o log do webhook sempre
        cur.execute(
            "INSERT INTO webhook_logs (project_id, payload, status_code) VALUES (%s, %s, %s)",
            (
                project["project_id"] if project else None,
                json.dumps(payload),
                status_code,
            ),
        )
        conn.commit()

        if not project:
            return {"message": "Repositório não cadastrado, evento ignorado"}

        project_id = project["project_id"]

        # Só processa eventos de Pull Request
        if event == "pull_request":
            action = payload.get("action")
            pr = payload.get("pull_request", {})

            if action in ["opened", "synchronize", "reopened"]:
                mr_external_id = pr.get("number")
                author_name = pr.get("user", {}).get("login", "desconhecido")

                # Busca regras ativas do projeto
                cur.execute(
                    """
                    SELECT br.name, br.description, br.risk_level
                    FROM business_rules br
                    JOIN project_business_rules pbr ON br.rule_id = pbr.rule_id
                    WHERE pbr.project_id = %s AND pbr.is_active = TRUE AND br.is_active = TRUE
                    """,
                    (project_id,),
                )
                rules = cur.fetchall()

                # ⚠️ AQUI: chame sua IA com as regras e o PR
                # Por enquanto, salvamos um feedback placeholder
                ai_feedback = f"PR #{mr_external_id} recebido. {len(rules)} regras aplicadas. (Integrar IA aqui)"
                score = 75  # placeholder

                cur.execute(
                    """
                    INSERT INTO analysis_history (project_id, mr_external_id, score, author_name, ai_feedback)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (project_id, mr_external_id, score, author_name, ai_feedback),
                )
                conn.commit()

                return {
                    "message": "PR analisado com sucesso",
                    "pr": mr_external_id,
                    "rules_applied": len(rules),
                    "score": score,
                }

        return {"message": f"Evento '{event}' recebido mas não processado"}

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cur.close()
        conn.close()


@router.get("/history/{project_id}")
def get_history(project_id: int):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT * FROM analysis_history WHERE project_id = %s ORDER BY analyzed_at DESC",
            (project_id,),
        )
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()
