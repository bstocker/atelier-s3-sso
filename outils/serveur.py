#!/usr/bin/env python3
"""Démarre, arrête ou remet à zéro les trois serveurs de l'atelier : annuaire, Keycloak, portail.

    python outils/serveur.py demarrer    # garde votre configuration si elle existe
    python outils/serveur.py zero        # tout repart de l'état initial
    python outils/serveur.py arreter
"""
from __future__ import annotations

import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import requests

import logivia
from contexte import ENV, ETAT, KC_INTERNE, KC_PUBLIC, PORT_KC, PORT_LDAP, PORT_PORTAIL, PORTAIL_PUBLIC, RACINE, preparer_env
from keycloak import ADMIN as KC_ADMIN, MDP as KC_MDP, ErreurKeycloak, Keycloak

DOSSIER_LDAP = ETAT / "annuaire"
KC = Path(os.environ.get("KC_HOME", "/opt/keycloak"))
ADMIN, MDP = "cn=admin,dc=alcyon,dc=example", "alcyon-demo"
SLAPD = shutil.which("slapd") or "/usr/sbin/slapd"


def ouvert(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def lancer_annuaire(dossier: Path, port: int) -> None:
    """Lance slapd dans `dossier` et charge les données initiales si la base est vide."""
    if not Path(SLAPD).exists():
        sys.exit("OpenLDAP (slapd) n'est pas installé ici. Ouvrez l'atelier dans son Codespace.")
    donnees = dossier / "donnees"
    neuf = not (donnees / "data.mdb").exists()
    donnees.mkdir(parents=True, exist_ok=True)
    modele = (RACINE / "annuaire" / "slapd.conf.modele").read_text(encoding="utf-8")
    conf = dossier / "slapd.conf"
    conf.write_text(modele.replace("@RACINE@", str(RACINE)).replace("@DOSSIER@", str(dossier)), encoding="utf-8")
    r = subprocess.run([SLAPD, "-f", str(conf), "-h", f"ldap://127.0.0.1:{port}"], capture_output=True, text=True)
    for _ in range(100):
        if ouvert(port):
            break
        time.sleep(0.05)
    else:
        sys.exit(f"L'annuaire ne démarre pas.\n{r.stderr.strip()}")
    if neuf:
        r = subprocess.run(["ldapadd", "-x", "-e", "relax", "-H", f"ldap://127.0.0.1:{port}", "-D", ADMIN, "-w", MDP,
                            "-f", str(RACINE / "annuaire" / "initial.ldif")], capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"Chargement des données impossible.\n{r.stderr.strip()}")


def vivant(pid: int) -> bool:
    """Faux si le processus est terminé, même si le conteneur ne l'a pas encore nettoyé (état Z)."""
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except (FileNotFoundError, ProcessLookupError):
        return False


def stopper(pid: Path) -> None:
    if not pid.exists():
        return
    try:
        n = int(pid.read_text())
        os.kill(n, signal.SIGTERM)
        for _ in range(600):
            if not vivant(n):
                break
            time.sleep(0.025)
    except (ProcessLookupError, ValueError):
        pass
    pid.unlink(missing_ok=True)


def lancer(nom: str, commande: list[str], env: dict | None = None) -> None:
    """Lance un serveur en arrière-plan ; sa sortie va dans .etat/<nom>.log."""
    with open(ETAT / f"{nom}.log", "ab") as log:
        p = subprocess.Popen(commande, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True,
                             cwd=RACINE, env={**os.environ, **(env or {})})
    (ETAT / f"{nom}.pid").write_text(str(p.pid))


def lancer_keycloak() -> None:
    if not (KC / "bin" / "kc.sh").exists():
        sys.exit("Keycloak n'est pas installé ici. Ouvrez l'atelier dans son Codespace.")
    print("Keycloak démarre (30 à 60 secondes)...", flush=True)
    lancer("keycloak", [str(KC / "bin" / "kc.sh"), "start-dev", f"--http-port={PORT_KC}", f"--hostname={KC_PUBLIC}",
                        "--hostname-backchannel-dynamic=true"],
           {"KC_BOOTSTRAP_ADMIN_USERNAME": KC_ADMIN, "KC_BOOTSTRAP_ADMIN_PASSWORD": KC_MDP})
    session = requests.Session()
    session.trust_env = False
    for _ in range(240):
        try:
            if session.get(f"{KC_INTERNE}/realms/master", timeout=2).ok:
                return
        except requests.RequestException:
            pass
        time.sleep(1)
    sys.exit("Keycloak ne démarre pas. Lisez la fin de .etat/keycloak.log, puis relancez : make demarrer")


def autoriser_console(kc: Keycloak) -> None:
    """Codespaces remplace l'en-tête Origin du navigateur par une adresse localhost. Keycloak ne la reconnaît pas et
    refuse sa propre console (« Something went wrong »). On l'accepte, pour la console d'administration seulement. À ne
    jamais faire en production."""
    if KC_PUBLIC == KC_INTERNE:
        return
    c = kc.client("master", "security-admin-console")
    if "*" not in c["webOrigins"]:
        c["webOrigins"] = ["*"]
        kc.modifier(f"/master/clients/{c['id']}", c)


def publier_ports() -> None:
    """Rend publiques les adresses de la console et du portail, pour qu'une fenêtre privée s'ouvre sans compte GitHub.
    Codespaces les repasse en privé à chaque arrêt : on recommence donc à chaque démarrage."""
    nom = os.environ.get("CODESPACE_NAME")
    if not nom:
        return
    commande = ["gh", "codespace", "ports", "visibility", f"{PORT_KC}:public", f"{PORT_PORTAIL}:public", "-c", nom]
    erreur = ""
    for essai in range(2):
        if essai:
            time.sleep(3)
        try:
            r = subprocess.run(commande, capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL)
        except FileNotFoundError:
            erreur = "l'outil gh n'est pas installé dans ce Codespace"
            break
        except subprocess.TimeoutExpired:
            erreur = "pas de réponse de GitHub"
            continue
        if r.returncode == 0:
            print("Les adresses de la console et du portail sont publiques : une fenêtre privée s'ouvre sans compte GitHub.")
            return
        erreur = (r.stderr.strip().splitlines() or ["erreur inconnue"])[-1]
    print(f"""Les adresses n'ont pas pu être rendues publiques ({erreur}).
Faites-le à la main : onglet PORTS, clic droit sur le port {PORT_KC}, Port Visibility → Public. Pareil pour le port {PORT_PORTAIL}.""")


def liens() -> None:
    print(f"""
  Console Keycloak   {KC_PUBLIC}/admin        compte : {KC_ADMIN} / {KC_MDP}
  Portail Paiements  {PORTAIL_PUBLIC}
  Adresse de retour  {PORTAIL_PUBLIC}/retour      à recopier à l'exercice 2
  Annuaire LDAP      ldap://localhost:{PORT_LDAP}     (depuis le Codespace seulement)
""")


def demarrer() -> None:
    ETAT.mkdir(exist_ok=True)
    preparer_env()
    if not ouvert(PORT_LDAP):
        lancer_annuaire(DOSSIER_LDAP, PORT_LDAP)
    if not ouvert(PORT_KC):
        lancer_keycloak()
    try:
        kc = Keycloak()
        autoriser_console(kc)
        logivia.preparer(kc)
    except ErreurKeycloak as e:
        sys.exit(str(e))
    if not ouvert(PORT_PORTAIL):
        lancer("portail", [sys.executable, str(RACINE / "portail" / "app.py")])
    publier_ports()


def arreter() -> None:
    for nom in ("portail", "keycloak"):
        stopper(ETAT / f"{nom}.pid")
    stopper(DOSSIER_LDAP / "slapd.pid")


def main() -> int:
    action = sys.argv[1] if len(sys.argv) > 1 else "demarrer"
    if action in ("arreter", "zero"):
        arreter()
        if action == "arreter":
            print("Serveurs arrêtés.")
            return 0
        shutil.rmtree(ETAT, ignore_errors=True)
        shutil.rmtree(KC / "data" / "h2", ignore_errors=True)
        ENV.unlink(missing_ok=True)
    if action in ("demarrer", "zero"):
        demarrer()
    if action == "public":
        publier_ports()
        return 0
    liens()
    return 0


if __name__ == "__main__":
    sys.exit(main())
