#!/usr/bin/env python3
"""Lit (make jeton) ou falsifie (make falsifier) les derniers jetons reçus par le portail."""
from __future__ import annotations

import base64
import json
import sys
import time

import requests

from contexte import ETAT, PORT_PORTAIL

NOTES = {"iss": "émetteur", "aud": "destinataire", "sub": "identifiant interne de la personne", "exp": "expire à", "iat": "émis à",
         "auth_time": "connexion à", "azp": "application qui a demandé le jeton", "acr": "niveau d'authentification",
         "groups": "groupes : les droits", "preferred_username": "identifiant de connexion", "nonce": "anti-rejeu", "sid": "session SSO",
         "scope": "ce que l'application a demandé"}
GRIS, GRAS, ROUGE, FIN = "\033[90m", "\033[1m", "\033[31m", "\033[0m"


def morceau(m: str) -> dict:
    return json.loads(base64.urlsafe_b64decode(m + "=" * (-len(m) % 4)))


def coder(d: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()


def afficher(titre: str, jeton: str) -> None:
    entete, corps, signature = jeton.split(".")
    d = morceau(corps)
    print(f"\n{GRAS}{titre}{FIN}\n  1. En-tête    {json.dumps(morceau(entete))}\n  2. Contenu")
    for k, v in d.items():
        note = NOTES.get(k, "")
        if k in ("exp", "iat", "auth_time"):
            note += time.strftime(" %H:%M:%S", time.localtime(v))
        print(f"       {k:<20} {json.dumps(v, ensure_ascii=False)}" + (f"   {GRIS}← {note}{FIN}" if note else ""))
    print(f"  3. Signature  {signature[:40]}...")
    print(f"  Durée de vie : exp - iat = {d['exp'] - d['iat']} secondes")


def main() -> int:
    f = ETAT / "derniers-jetons.json"
    if not f.exists():
        print("Aucun jeton : connectez-vous d'abord au portail.")
        return 1
    jetons = json.loads(f.read_text(encoding="utf-8"))
    if len(sys.argv) < 2 or sys.argv[1] != "falsifier":
        afficher("ID TOKEN : qui est la personne ? (destiné au portail)", jetons["id_token"])
        afficher("ACCESS TOKEN : que peut-on demander en son nom ?", jetons["access_token"])
        print("\nUn jeton se lit sans clé : il est encodé en base64, pas chiffré. N'y mettez jamais un secret.\n")
        return 0

    s = requests.Session()
    s.trust_env = False

    def appeler(titre: str, jeton: str) -> None:
        r = s.get(f"http://localhost:{PORT_PORTAIL}/api/virements", headers={"Authorization": f"Bearer {jeton}"}, timeout=10)
        print(f"\n{GRAS}{titre}{FIN}\n  Réponse du portail : {r.status_code} {json.dumps(r.json(), ensure_ascii=False)}")

    vrai = jetons["access_token"]
    entete, corps, signature = vrai.split(".")
    d = morceau(corps)
    if d["exp"] < time.time():
        print("Ce jeton a expiré : rechargez la page du portail (ou reconnectez-vous), puis recommencez.")
        return 1
    appeler(f"1. Le vrai jeton de {d.get('preferred_username')}", vrai)
    d["groups"] = ["GRP-SAP-PAIEMENTS", "GRP-BANQUE", "GRP-ADMIN-SERVEURS"]
    appeler("2. Le même, avec des groupes ajoutés à la main", f"{entete}.{coder(d)}.{signature}")
    appeler("3. Le même, en déclarant qu'il n'est pas signé (alg: none)", f"{coder({'alg': 'none', 'typ': 'JWT'})}.{coder(d)}.")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
