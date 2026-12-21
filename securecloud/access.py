"""Optional offline bearer verification using an operator-pinned public key.

No token issuance, passwords, OIDC discovery, key downloads or network access.
The default fixture mode intentionally retains the local unauthenticated demo.
"""
from dataclasses import dataclass
import os
from pathlib import Path
import re

from fastapi import HTTPException


@dataclass(frozen=True)
class AccessSettings:
    mode: str = "demo"
    public_key: str = ""
    issuer: str = ""
    audience: str = ""
    workspace_id: str = ""

    def __post_init__(self):
        if self.mode not in {"demo", "bearer"}:
            raise ValueError("Access mode must be demo or bearer")
        if not isinstance(self.workspace_id, str) or (self.workspace_id and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", self.workspace_id)):
            raise ValueError("Workspace identifier must contain 1-64 letters, digits, underscores or hyphens")
        if self.workspace_id and self.mode != "bearer":
            raise ValueError("Workspace binding requires bearer mode")
        if self.mode == "bearer":
            if not all((self.public_key, self.issuer, self.audience)):
                raise ValueError("Bearer mode requires a public key, issuer and audience")
            from cryptography.hazmat.primitives.serialization import load_pem_public_key
            from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
            try:
                key = load_pem_public_key(self.public_key.encode())
            except (ValueError, TypeError):
                raise ValueError("Bearer public key is invalid") from None
            if not isinstance(key, RSAPublicKey) or key.key_size < 2048:
                raise ValueError("Bearer mode requires an RSA public key of at least 2048 bits")

    @classmethod
    def from_environment(cls):
        mode = os.environ.get("SECURECLOUD_AUTH_MODE", "demo")
        if mode == "demo":
            return cls(workspace_id=os.environ.get("SECURECLOUD_WORKSPACE_ID", ""))
        key_path = os.environ.get("SECURECLOUD_AUTH_PUBLIC_KEY_FILE", "")
        if not key_path:
            raise ValueError("Bearer mode requires a public key file")
        return cls(mode, Path(key_path).read_text(encoding="utf-8"),
                   os.environ.get("SECURECLOUD_AUTH_ISSUER", ""),
                   os.environ.get("SECURECLOUD_AUTH_AUDIENCE", ""),
                   os.environ.get("SECURECLOUD_WORKSPACE_ID", ""))


@dataclass(frozen=True)
class Principal:
    subject: str
    roles: frozenset[str]


def verify_access(header: str, settings: AccessSettings) -> Principal:
    import jwt
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token or len(token) > 16384:
        raise HTTPException(401, "A valid access token is required", headers={"WWW-Authenticate": "Bearer"})
    try:
        claims = jwt.decode(token, settings.public_key, algorithms=["RS256"],
                            issuer=settings.issuer, audience=settings.audience,
                            options={"require": ["sub", "exp", "iat", "iss", "aud"]})
        subject, roles = claims["sub"], claims.get("roles", [])
        if settings.workspace_id and claims.get("workspace_id") != settings.workspace_id:
            raise ValueError()
        if not isinstance(subject, str) or not 1 <= len(subject) <= 200:
            raise ValueError()
        if not isinstance(roles, list) or not roles or any(r not in {"viewer", "analyst", "reviewer", "admin"} for r in roles):
            raise ValueError()
        return Principal(subject, frozenset(roles))
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(401, "A valid access token is required", headers={"WWW-Authenticate": "Bearer"}) from None


def authorize(principal: Principal, method: str, path: str):
    if method == "GET" and path == "/api/operations/metrics" and "admin" not in principal.roles:
        raise HTTPException(403,"An admin role is required to inspect local API metrics")
    if method == "GET":
        return
    if method == "POST" and path in {"/api/recovery/rehearse", "/api/pilot/rehearse"} and "admin" in principal.roles:
        return
    if method == "POST" and path == "/api/review-package" and principal.roles & {"reviewer", "admin"}:
        return
    if method == "POST" and path in {"/api/offline-ai/evaluate","/api/cloud-snapshots/compare"} and principal.roles & {"analyst","admin"}:
        return
    analyst = path == "/api/cases" or bool(re.fullmatch(r"/api/cases/[^/]+/drafts", path)) or path == "/api/evaluation-analysis"
    reviewer = bool(re.fullmatch(r"/api/cases/[^/]+/(?:demo-review|drafts/[0-9]+/review)", path))
    if method == "POST" and ((analyst and "analyst" in principal.roles) or (reviewer and "reviewer" in principal.roles)):
        return
    raise HTTPException(403, "This role cannot perform that action")


def independent_reviewer(db, case_id, principal, revision=None):
    if principal is None:
        return
    owner = db.execute("SELECT subject FROM demo_case_actor WHERE case_id=?", (case_id,)).fetchone()
    draft = None if revision is None else db.execute(
        "SELECT subject FROM demo_draft_actor WHERE case_id=? AND revision=?", (case_id, revision)).fetchone()
    if owner is None or (revision is not None and draft is None):
        raise HTTPException(409, "Independent review requires recorded authorship; create a new secured case")
    if owner["subject"] == principal.subject or (draft and draft["subject"] == principal.subject):
        raise HTTPException(403, "A different reviewer must decide this case or draft")
