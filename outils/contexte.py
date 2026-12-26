"""Chemins, adresses et petits outils communs de l'atelier."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
TRAVAIL, DONNEES, LIVRABLES = RACINE / "travail", RACINE / "donnees", RACINE / "livrables"
ETAT = RACINE / ".etat"                      # fichiers de travail des outils, jamais envoyés sur GitHub
ENV = RACINE / ".env"                        # le secret du portail, jamais envoyé sur GitHub
JOUR = "2027-01-19"

PORT_LDAP, PORT_KC, PORT_PORTAIL = 1389, 8080, 5000
KC_INTERNE = f"http://localhost:{PORT_KC}"   # de serveur à serveur
MDP_DEMO = "Demo-2027!"
sys.dont_write_bytecode = True


def publique(port: int) -> str:
    """L'adresse vue depuis votre navigateur : celle du Codespace, ou localhost en local."""
    nom = os.environ.get("CODESPACE_NAME")
    if nom:
        domaine = os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
        return f"https://{nom}-{port}.{domaine}"
    return f"http://localhost:{port}"


KC_PUBLIC, PORTAIL_PUBLIC = publique(PORT_KC), publique(PORT_PORTAIL)
RETOUR = f"{PORTAIL_PUBLIC}/retour"


def lire_env() -> dict[str, str]:
    """Lit .env (NOM=valeur, une ligne par réglage)."""
    d = {}
    if ENV.exists():
        for ligne in ENV.read_text(encoding="utf-8").splitlines():
            if "=" in ligne and not ligne.lstrip().startswith("#"):
                k, v = ligne.split("=", 1)
                d[k.strip()] = v.strip().strip('"').strip("'")
    return d


def preparer_env() -> None:
    if not ENV.exists():
        ENV.write_text((RACINE / "portail" / "env.modele").read_text(encoding="utf-8"), encoding="utf-8")


def journal_portail() -> list[dict]:
    """Les évènements notés par le portail : connexions, refus, renouvellements."""
    f = ETAT / "portail.jsonl"
    if not f.exists():
        return []
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
