#!/usr/bin/env python3
"""Joue le départ (make depart) de Paul Garnier dans l'annuaire, ou l'annule (make retour) pour recommencer."""
from __future__ import annotations

import json
import sys
import time

import warnings

warnings.filterwarnings("ignore")

from ldap3 import MODIFY_ADD, MODIFY_DELETE, MODIFY_REPLACE, Connection, Server  # noqa: E402
from ldap3.core.exceptions import LDAPException  # noqa: E402

from contexte import ETAT, PORT_LDAP, journal_portail  # noqa: E402

BASE = "dc=alcyon,dc=example"
UID, DN = "pgarnier", f"uid=pgarnier,ou=Personnes,{BASE}"
GROUPES = ("GRP-M365", "GRP-INTRANET", "GRP-SITE-SIEGE", "GRP-SAP-FACTURES", "GRP-SAP-CONSULTATION")


def noter(evenement: str) -> None:
    with open(ETAT / "portail.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"heure": int(time.time()), "evenement": evenement, "uid": UID}) + "\n")


def main() -> int:
    try:
        c = Connection(Server("127.0.0.1", port=PORT_LDAP), f"cn=admin,{BASE}", "alcyon-demo", auto_bind=True)
    except LDAPException:
        print("Annuaire injoignable. Lancez : make demarrer")
        return 1
    retour = len(sys.argv) > 1 and sys.argv[1] == "retour"
    if not retour and not any(x["evenement"] == "connexion" and x.get("uid") == UID for x in journal_portail()):
        print("Connectez d'abord pgarnier au portail et laissez la page ouverte : c'est sa session que l'on veut observer.")
        return 1
    c.modify(DN, {"pwdAccountLockedTime": [(MODIFY_DELETE, [])] if retour else [(MODIFY_REPLACE, ["000001010000Z"])]})
    for g in GROUPES:
        c.modify(f"cn={g},ou=Groupes,{BASE}", {"member": [(MODIFY_ADD if retour else MODIFY_DELETE, [DN])]})
    if retour:
        print("Paul Garnier est revenu : compte déverrouillé, droits rendus. Vous pouvez recommencer.")
        return 0
    noter("depart")
    print(f"""Départ de Paul Garnier, traité comme en séance 2 :
  ✔ compte verrouillé dans l'annuaire
  ✔ {len(GROUPES)} groupes retirés
  … déplacement vers ou=Desactives cette nuit

Est-il vraiment dehors ? Retournez sur sa page du portail et rechargez-la.""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
