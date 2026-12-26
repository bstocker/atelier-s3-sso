"""Prépare le realm « logivia » : le fournisseur d'identité du partenaire, déjà en service."""
from __future__ import annotations

from contexte import KC_PUBLIC
from keycloak import Keycloak

SECRET = "logivia-demo-secret"


def personne(uid: str, prenom: str, nom: str, mail: str) -> dict:
    return {"username": uid, "enabled": True, "firstName": prenom, "lastName": nom, "email": mail, "emailVerified": True,
            "credentials": [{"type": "password", "value": "Logivia-2027!", "temporary": False}]}


def preparer(kc: Keycloak) -> None:
    if kc.lire("/logivia"):
        return
    kc.creer("", {
        "realm": "logivia", "enabled": True, "displayName": "Logivia (transporteur, partenaire d'Alcyon)",
        "internationalizationEnabled": True, "supportedLocales": ["fr"], "defaultLocale": "fr",
        "clients": [{"clientId": "courtage-alcyon", "name": "Confiance accordée au Groupement Alcyon", "enabled": True,
                     "protocol": "openid-connect", "publicClient": False, "secret": SECRET, "standardFlowEnabled": True,
                     "directAccessGrantsEnabled": False,
                     "redirectUris": [f"{KC_PUBLIC}/realms/alcyon/broker/logivia/endpoint"],
                     "attributes": {"post.logout.redirect.uris": f"{KC_PUBLIC}/realms/alcyon/broker/logivia/endpoint/logout_response"}}],
        "users": [personne("nferrand", "Nora", "Ferrand", "nferrand@logivia.example"),
                  # Le compte piégé du cas d'usurpation : une adresse e-mail qui n'est pas celle de Logivia
                  personne("intrus", "Compte", "Piraté", "cmoreau@alcyon.example")],
    })
