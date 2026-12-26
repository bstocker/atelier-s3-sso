"""Petit client de l'API d'administration de Keycloak (vous n'avez pas à modifier ce fichier)."""
from __future__ import annotations

import requests

from contexte import KC_INTERNE

ADMIN, MDP = "admin", "alcyon-demo"


class ErreurKeycloak(Exception):
    """Keycloak est injoignable ou refuse l'opération."""


class Keycloak:
    def __init__(self) -> None:
        self.s = requests.Session()
        self.s.trust_env = False  # localhost ne passe jamais par un proxy
        try:
            r = self.s.post(f"{KC_INTERNE}/realms/master/protocol/openid-connect/token", timeout=20, data={
                "grant_type": "password", "client_id": "admin-cli", "username": ADMIN, "password": MDP})
        except requests.RequestException as e:
            raise ErreurKeycloak("Keycloak ne répond pas. Lancez : make demarrer") from e
        if r.status_code != 200:
            raise ErreurKeycloak(f"Keycloak refuse le compte admin ({r.status_code}). Son mot de passe a-t-il été changé ?")
        self.s.headers["Authorization"] = "Bearer " + r.json()["access_token"]

    def _appel(self, methode: str, chemin: str, **kw):
        r = self.s.request(methode, f"{KC_INTERNE}/admin/realms{chemin}", timeout=60, **kw)
        if r.status_code == 404 and methode == "GET":
            return None
        if r.status_code >= 400:
            raise ErreurKeycloak(f"{methode} {chemin} : {r.status_code} {r.text[:300]}")
        return r.json() if r.content and "json" in r.headers.get("Content-Type", "") else r.headers.get("Location", "")

    def lire(self, chemin: str, **params):
        return self._appel("GET", chemin, params=params)

    def creer(self, chemin: str, corps=None):
        return self._appel("POST", chemin, json=corps if corps is not None else {})

    def modifier(self, chemin: str, corps: dict):
        return self._appel("PUT", chemin, json=corps)

    def supprimer(self, chemin: str):
        return self._appel("DELETE", chemin)

    # ------------------------------------------------------------- raccourcis
    def client(self, realm: str, client_id: str) -> dict | None:
        r = self.lire(f"/{realm}/clients", clientId=client_id)
        return r[0] if r else None

    def composants(self, realm: str, type_: str, parent: str = "") -> list[dict]:
        p = {"type": type_}
        if parent:
            p["parent"] = parent
        return self.lire(f"/{realm}/components", **p) or []

    def utilisateur(self, realm: str, nom: str) -> dict | None:
        r = self.lire(f"/{realm}/users", username=nom, exact="true")
        return r[0] if r else None
