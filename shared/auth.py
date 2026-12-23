import hmac
import os
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Security
from fastapi.security import APIKeyHeader
from pydantic import BaseModel

from shared.db import create_api_key, get_conn, hash_key, list_api_keys, revoke_api_key

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

def make_auth_dependency(portal_id: str):
    def verify_key(provided: str | None = Security(api_key_header)) -> dict:
        if os.getenv("PORTAL_AUTH_ENABLED", "true").lower() == "false":
            return {"key_id": "AUTH-DISABLED", "scope": "all"}
        if not provided:
            raise HTTPException(
                status_code=401,
                detail="Missing X-API-Key header. Open the 'API Keys' tab on this portal to generate one.",
            )
        digest = hash_key(provided.strip())
        conn = get_conn(readonly=False)
        rows = conn.execute(
            "SELECT key_id, label, scope, key_hash FROM api_keys WHERE is_active=1"
        ).fetchall()
        matched = None
        for r in rows:
            if hmac.compare_digest(r["key_hash"], digest):
                matched = dict(r)
                break
        if not matched:
            conn.close()
            raise HTTPException(status_code=401, detail="Invalid or revoked X-API-Key.")
        if matched["scope"] not in ("all", portal_id):
            conn.close()
            raise HTTPException(
                status_code=403,
                detail=f"Key scope '{matched['scope']}' cannot access '{portal_id}'.",
            )
        conn.execute(
            "UPDATE api_keys SET last_used_at=? WHERE key_id=?",
            (datetime.now(timezone.utc).isoformat(timespec="seconds"), matched["key_id"]),
        )
        conn.commit()
        conn.close()
        return {"key_id": matched["key_id"], "label": matched["label"], "scope": matched["scope"]}
    return verify_key

class CreateKeyPayload(BaseModel):
    label: str = "Underwriting Agent Key"
    scope: str = "all"

def build_key_admin_router(portal_id: str) -> APIRouter:
    router = APIRouter(prefix="/ui/keys", tags=["Local Mock API Keys"])

    @router.get("")
    def ui_list_keys():
        return {"portal": portal_id, "keys": list_api_keys()}

    @router.post("")
    def ui_create_key(payload: CreateKeyPayload):
        try:
            return create_api_key(payload.label, payload.scope)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.delete("/{key_id}")
    def ui_revoke_key(key_id: str):
        if not revoke_api_key(key_id):
            raise HTTPException(status_code=404, detail=f"Key {key_id} not found.")
        return {"revoked": True, "key_id": key_id}

    return router
