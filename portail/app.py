"""Portail Paiements : l'application à protéger. Vous n'avez pas à modifier ce fichier.

Le portail ne connaît aucun mot de passe. Il délègue la connexion à IDP-ALCYON (Keycloak) avec
OpenID Connect, puis il lit les droits dans le jeton. La page « Coulisses » montre chaque échange.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

import jwt
import requests
from flask import Flask, jsonify, redirect, render_template, request, session, url_for

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outils"))
from contexte import DONNEES, ETAT, KC_INTERNE, KC_PUBLIC, PORT_PORTAIL, PORTAIL_PUBLIC, RETOUR, lire_env  # noqa: E402

app = Flask(__name__)
ETAT.mkdir(exist_ok=True)
_cle = ETAT / "cle-session"
if not _cle.exists():
    _cle.write_text(secrets.token_hex(32))
app.secret_key = _cle.read_text()
app.config.update(SESSION_COOKIE_NAME="portail", SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=PORTAIL_PUBLIC.startswith("https"))

OIDC = "/realms/alcyon/protocol/openid-connect"
EMETTEUR = f"{KC_PUBLIC}/realms/alcyon"
GROUPE_LECTURE, GROUPE_PAIEMENT = ("GRP-SAP-FACTURES", "GRP-SAP-CONSULTATION"), "GRP-SAP-PAIEMENTS"
SEUIL = 100_000
SESSIONS: dict[str, dict] = {}   # les jetons restent sur le serveur ; le navigateur n'a qu'un cookie
VALIDES: dict[str, str] = {}
http = requests.Session()
http.trust_env = False


def noter(evenement: str, **details) -> None:
    with open(ETAT / "portail.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"heure": int(time.time()), "evenement": evenement, **details}, ensure_ascii=False) + "\n")


def verifier_jeton(jeton: str, destinataire: str | None = None) -> dict:
    """Signature, émetteur, dates, destinataire : les quatre contrôles d'un jeton."""
    alg = jwt.get_unverified_header(jeton).get("alg")
    if alg != "RS256":
        raise jwt.InvalidTokenError(f"algorithme refusé : {alg}")
    kid = jwt.get_unverified_header(jeton).get("kid")
    cles = http.get(f"{KC_INTERNE}{OIDC}/certs", timeout=10).json()["keys"]
    cle = next((c for c in cles if c["kid"] == kid), None)
    if cle is None:
        raise jwt.InvalidTokenError("clé de signature inconnue")
    d = jwt.decode(jeton, jwt.PyJWK(cle).key, algorithms=["RS256"], issuer=EMETTEUR, leeway=5,
                   audience=destinataire, options={"verify_aud": destinataire is not None})
    if d.get("azp") != lire_env().get("CLIENT_ID"):
        raise jwt.InvalidTokenError("jeton émis pour une autre application")
    return d


def motif(e: Exception) -> str:
    """Les messages de la bibliothèque, en français."""
    if isinstance(e, jwt.InvalidSignatureError):
        return "signature invalide : le contenu a été modifié après l'émission"
    if isinstance(e, jwt.ExpiredSignatureError):
        return "jeton expiré"
    if isinstance(e, jwt.InvalidIssuerError):
        return "émetteur inconnu"
    return str(e)


def groupes(d: dict) -> list[str]:
    g = d.get("groups") or []
    return sorted(x for x in g if isinstance(x, str))


def ma_session() -> dict | None:
    return SESSIONS.get(session.get("id", ""))


def garder(s: dict, jetons: dict) -> None:
    s["jetons"] = {**s.get("jetons", {}), **jetons}
    s["acces"] = jwt.decode(s["jetons"]["access_token"], options={"verify_signature": False})
    s["identite"] = jwt.decode(s["jetons"]["id_token"], options={"verify_signature": False})
    (ETAT / "derniers-jetons.json").write_text(json.dumps(s["jetons"]), encoding="utf-8")


def echanger(donnees: dict) -> requests.Response:
    env = lire_env()
    return http.post(f"{KC_INTERNE}{OIDC}/token", data=donnees, timeout=20,
                     auth=(env.get("CLIENT_ID", ""), env.get("CLIENT_SECRET", "")))


def rafraichir(s: dict) -> bool:
    """Le jeton d'accès a expiré : le portail en demande un autre avec le refresh token."""
    if s["acces"]["exp"] > time.time():
        return True
    r = echanger({"grant_type": "refresh_token", "refresh_token": s["jetons"]["refresh_token"]})
    qui = s["identite"].get("preferred_username", "?")
    if r.status_code != 200:
        raison = r.json().get("error_description", r.text[:200])
        noter("renouvellement_refuse", uid=qui, motif=raison)
        s["fin"] = raison
        return False
    garder(s, r.json())
    s["renouvellements"] = s.get("renouvellements", 0) + 1
    noter("renouvellement", uid=qui)
    return True


@app.template_filter("euros")
def euros(n: float) -> str:
    return f"{n:,.0f} €".replace(",", " ")


@app.template_filter("joli")
def joli(d) -> str:
    return json.dumps(d, indent=2, ensure_ascii=False)


@app.template_filter("heure")
def heure(t: int) -> str:
    return time.strftime("%H:%M:%S", time.localtime(t))


def page_erreur(titre: str, texte: str, code: int = 400):
    noter("erreur", titre=titre, texte=texte)
    return render_template("erreur.html", titre=titre, texte=texte), code


@app.get("/")
def accueil():
    env, s = lire_env(), ma_session()
    if s and not rafraichir(s):
        SESSIONS.pop(session.pop("id"), None)
        return render_template("accueil.html", s=None, pret=True, fin=s["fin"])
    if not s:
        return render_template("accueil.html", s=None, pret=bool(env.get("CLIENT_SECRET")), fin=None)
    g = groupes(s["acces"])
    virements = json.loads((DONNEES / "virements.json").read_text(encoding="utf-8"))
    return render_template("accueil.html", s=s, qui=s["identite"], groupes=g, virements=virements, valides=VALIDES,
                           lecture=GROUPE_PAIEMENT in g or any(x in g for x in GROUPE_LECTURE),
                           paiement=GROUPE_PAIEMENT in g, reste=int(s["acces"]["exp"] - time.time()),
                           message=session.pop("message", None))


@app.get("/connexion")
def connexion(acr: str | None = None):
    env = lire_env()
    if not env.get("CLIENT_SECRET"):
        return page_erreur("Le portail n'a pas encore de secret", "Exercice 2 : collez le Client secret dans le fichier .env.")
    etat, nonce, verif = secrets.token_urlsafe(16), secrets.token_urlsafe(16), secrets.token_urlsafe(48)
    defi = base64.urlsafe_b64encode(hashlib.sha256(verif.encode()).digest()).rstrip(b"=").decode()
    p = {"response_type": "code", "client_id": env["CLIENT_ID"], "redirect_uri": RETOUR, "scope": "openid profile email",
         "state": etat, "nonce": nonce, "code_challenge": defi, "code_challenge_method": "S256"}
    if acr:
        p["claims"] = json.dumps({"id_token": {"acr": {"essential": True, "values": [acr]}}})
    session["depart"] = {"state": etat, "nonce": nonce, "verif": verif, "demande": p}
    return redirect(f"{KC_PUBLIC}{OIDC}/auth?{urlencode(p)}")


@app.get("/retour")
def retour():
    depart = session.pop("depart", None)
    if request.args.get("error"):
        return page_erreur("Keycloak a refusé la demande", f"{request.args['error']} : {request.args.get('error_description', '')}")
    if not depart or not secrets.compare_digest(request.args.get("state", ""), depart["state"]):
        return page_erreur("Réponse inattendue", "Le paramètre state ne correspond pas à une connexion lancée ici. Recommencez depuis le portail.")
    r = echanger({"grant_type": "authorization_code", "code": request.args.get("code", ""), "redirect_uri": RETOUR,
                  "code_verifier": depart["verif"]})
    if r.status_code != 200:
        d = r.json() if "json" in r.headers.get("Content-Type", "") else {}
        aide = " Vérifiez CLIENT_SECRET dans .env." if d.get("error") in ("unauthorized_client", "invalid_client") else ""
        return page_erreur("Keycloak refuse d'échanger le code", f"{d.get('error', r.status_code)} : {d.get('error_description', '')}.{aide}")
    jetons = r.json()
    identite = verifier_jeton(jetons["id_token"], lire_env()["CLIENT_ID"])
    if identite.get("nonce") != depart["nonce"]:
        return page_erreur("Jeton rejoué", "Le nonce du jeton n'est pas celui de cette connexion.")
    s = {"etapes": {"demande": depart["demande"], "code": request.args["code"][:12] + "...",
                    "echange": {"grant_type": "authorization_code", "code": "...", "redirect_uri": RETOUR,
                                "code_verifier": depart["verif"][:8] + "...", "authentification": "client_id + client_secret"},
                    "reponse": {k: (v[:18] + "..." if k.endswith("token") else v) for k, v in jetons.items()}}}
    garder(s, jetons)
    ancien = session.get("id")
    SESSIONS.pop(ancien, None)
    session["id"] = secrets.token_urlsafe(24)
    SESSIONS[session["id"]] = s
    noter("connexion", uid=identite.get("preferred_username"), acr=identite.get("acr"), amr=identite.get("amr"),
          groupes=groupes(s["acces"]), duree=s["acces"]["exp"] - s["acces"]["iat"], email=identite.get("email"))
    a_faire = session.pop("a_faire", None)
    if a_faire:
        return executer_virement(s, a_faire)
    return redirect(url_for("accueil"))


def executer_virement(s: dict, ref: str):
    v = next((x for x in json.loads((DONNEES / "virements.json").read_text(encoding="utf-8")) if x["id"] == ref), None)
    if v is None:
        return page_erreur("Virement inconnu", ref, 404)
    try:
        d = verifier_jeton(s["jetons"]["access_token"])
    except jwt.PyJWTError as e:
        return page_erreur("Jeton refusé", motif(e), 401)
    qui = d.get("preferred_username")
    if GROUPE_PAIEMENT not in groupes(d):
        noter("virement_refuse", uid=qui, virement=ref, motif="droit absent")
        return page_erreur("Action refusée", f"Le jeton de {qui} ne contient pas {GROUPE_PAIEMENT}.", 403)
    if lire_env().get("STEP_UP", "").lower() == "oui" and v["montant"] >= SEUIL and s["identite"].get("acr") != "renforce":
        if session.pop("renforcement", None) == ref:
            noter("virement_refuse", uid=qui, virement=ref, motif=f"acr {s['identite'].get('acr')}")
            return page_erreur("Authentification insuffisante", f"Niveau obtenu : acr = {s['identite'].get('acr')}. Niveau demandé : renforce. "
                               "Vérifiez le flux et la table ACR to LoA Mapping.", 403)
        session["a_faire"] = session["renforcement"] = ref
        noter("renforcement_demande", uid=qui, virement=ref)
        return connexion(acr="renforce")
    session.pop("renforcement", None)
    VALIDES[ref] = qui
    noter("virement_valide", uid=qui, virement=ref, montant=v["montant"], acr=s["identite"].get("acr"))
    session["message"] = f"Virement {ref} validé par {qui}."
    return redirect(url_for("accueil"))


@app.post("/valider/<ref>")
def valider(ref: str):
    s = ma_session()
    if not s or not rafraichir(s):
        return redirect(url_for("accueil"))
    session.pop("renforcement", None)
    return executer_virement(s, ref)


@app.get("/coulisses")
def coulisses():
    s = ma_session()
    if not s:
        return redirect(url_for("accueil"))
    return render_template("coulisses.html", s=s, kc=KC_PUBLIC)


@app.get("/api/virements")
def api():
    """La même donnée, pour une autre application : elle doit présenter un jeton d'accès."""
    entete = request.headers.get("Authorization", "")
    if not entete.startswith("Bearer "):
        return jsonify(erreur="jeton absent"), 401
    try:
        d = verifier_jeton(entete[7:])
    except (jwt.PyJWTError, ValueError) as e:
        return jsonify(erreur="jeton refusé", motif=motif(e)), 401
    return jsonify(utilisateur=d.get("preferred_username"), peut_payer=GROUPE_PAIEMENT in groupes(d))


@app.get("/deconnexion")
def deconnexion():
    s = SESSIONS.pop(session.pop("id", ""), None)
    if not s:
        return redirect(url_for("accueil"))
    noter("deconnexion", uid=s["identite"].get("preferred_username"))
    return redirect(f"{KC_PUBLIC}{OIDC}/logout?" + urlencode({"id_token_hint": s["jetons"]["id_token"],
                                                             "post_logout_redirect_uri": f"{PORTAIL_PUBLIC}/"}))


if __name__ == "__main__":
    app.run("127.0.0.1", PORT_PORTAIL, threaded=True)
