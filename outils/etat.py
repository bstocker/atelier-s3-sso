"""Photographie de votre configuration Keycloak : ce que make check contrôle.

La photo est enregistrée dans travail/etat-keycloak.json, à pousser sur GitHub : votre Keycloak disparaît avec
le Codespace, pas cette preuve. Elle ne contient aucun secret ni aucun mot de passe.
"""
from __future__ import annotations

import json

from contexte import PORTAIL_PUBLIC, RETOUR, TRAVAIL, journal_portail
from keycloak import Keycloak
from solutions import LDAP, MAPPER, R

FICHIER = TRAVAIL / "etat-keycloak.json"


def plat(composant: dict) -> dict:
    return {k: v[0] if v else "" for k, v in composant.get("config", {}).items() if k != "bindCredential"}


def flux(kc: Keycloak, alias: str) -> list[dict]:
    r = []
    for e in kc.lire(f"{R}/authentication/flows/{alias}/executions") or []:
        x = {"nom": e["displayName"], "type": e.get("providerId") or "sous-flux", "exigence": e["requirement"], "niveau": e["level"]}
        if e.get("authenticationConfig"):
            x["config"] = (kc.lire(f"{R}/authentication/config/{e['authenticationConfig']}") or {}).get("config", {})
        r.append(x)
    return r


def photographier(kc: Keycloak) -> dict:
    realm = kc.lire(R)
    if realm is None:
        return {"realm": None}
    d: dict = {"realm": {k: realm.get(k) for k in ("realm", "enabled", "browserFlow", "accessTokenLifespan", "ssoSessionIdleTimeout",
                                                   "ssoSessionMaxLifespan", "webAuthnPolicyPasswordlessPasskeysEnabled")}}
    d["realm"]["acr_loa"] = realm.get("attributes", {}).get("acr.loa.map", "")
    d["ldap"] = []
    for c in kc.composants("alcyon", LDAP):
        if c["providerId"] == "ldap":
            d["ldap"].append({"nom": c["name"], **plat(c), "mappers": [
                {"nom": m["name"], "type": m["providerId"], **plat(m)} for m in kc.composants("alcyon", MAPPER, c["id"])]})
    gens = kc.lire(f"{R}/users", max=500) or []
    d["utilisateurs"] = {"total": len(gens), "annuaire": sum(1 for u in gens if u.get("federationLink"))}
    d["otp"], d["passkeys"], d["partenaires"] = [], [], []
    for u in gens:
        types = {c["type"] for c in kc.lire(f"{R}/users/{u['id']}/credentials") or []}
        if "otp" in types:
            d["otp"].append(u["username"])
        if "webauthn-passwordless" in types:
            d["passkeys"].append(u["username"])
        liens = [i["identityProvider"] for i in kc.lire(f"{R}/users/{u['id']}/federated-identity") or []]
        if liens:
            d["partenaires"].append({"uid": u["username"], "email": u.get("email"), "fournisseurs": liens, "annuaire": bool(u.get("federationLink")),
                                     "groupes": [g["name"] for g in kc.lire(f"{R}/users/{u['id']}/groups") or []]})
    d["groupes"] = {}
    for g in kc.lire(f"{R}/groups", max=200) or []:
        d["groupes"][g["name"]] = [r["name"] for r in kc.lire(f"{R}/groups/{g['id']}/role-mappings/realm") or []]
    c = kc.client("alcyon", "portail-paiements")
    d["client"] = None
    if c:
        d["client"] = {k: c.get(k) for k in ("clientId", "publicClient", "standardFlowEnabled", "implicitFlowEnabled",
                                             "directAccessGrantsEnabled", "redirectUris")}
        d["client"]["pkce"] = c.get("attributes", {}).get("pkce.code.challenge.method", "")
        d["client"]["mappers"] = [{"type": m["protocolMapper"], **{k: m["config"].get(k) for k in ("claim.name", "full.path", "access.token.claim")}}
                                  for m in c.get("protocolMappers", [])]
    d["attendu"] = {"retour": RETOUR, "portail": PORTAIL_PUBLIC}
    d["flux"] = flux(kc, realm["browserFlow"])
    d["idp"] = [{"alias": i["alias"], "type": i["providerId"], "actif": i["enabled"], "trustEmail": i.get("trustEmail", False),
                 "flux": i.get("firstBrokerLoginFlowAlias"),
                 **{k: i["config"].get(k) for k in ("issuer", "clientId", "validateSignature", "pkceEnabled")},
                 "mappers": [{"type": m["identityProviderMapper"], "groupe": m["config"].get("group")}
                             for m in kc.lire(f"{R}/identity-provider/instances/{i['alias']}/mappers") or []]}
                for i in kc.lire(f"{R}/identity-provider/instances") or []]
    d["portail"] = [{k: v for k, v in e.items() if k != "email"} for e in journal_portail()][-200:]
    return d


def enregistrer(d: dict) -> None:
    FICHIER.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def relire() -> dict:
    return json.loads(FICHIER.read_text(encoding="utf-8")) if FICHIER.exists() else {"realm": None}
