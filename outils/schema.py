#!/usr/bin/env python3
"""Produit livrables/schema-authentification.md à partir de l'exercice 7 (make schema)."""
from __future__ import annotations

import sys

import yaml

import etat
import verifier
from contexte import LIVRABLES, TRAVAIL

NOMS = {"siege": "Siège", "paiements": "Paiements", "administrateurs": "Administrateurs", "caisse": "Caisse", "logivia": "Logivia", "assistant_ia": "Assistant d'IA"}
FACTEURS = {"mot_de_passe": "Mot de passe", "mot_de_passe_totp": "Mot de passe + TOTP", "passkey": "Passkey ou clé FIDO2",
            "badge_pin": "Badge + code PIN", "secret_machine": "Secret ou certificat d'application"}
PROTOCOLES = {"oidc": "OpenID Connect", "saml": "SAML 2.0", "client_credentials": "OAuth 2.0, client_credentials"}
GERANTS = {"alcyon": "Alcyon", "partenaire": "Le partenaire", "adherent": "L'adhérent"}


def cellule(v) -> str:
    return str(v).replace("|", "/").replace("\n", " ")


def duree(h) -> str:
    return f"{h * 60:g} min" if h < 1 else f"{h:g} h"


def main() -> int:
    r = verifier.ex7({})
    if not r.ok:
        print("Terminez d'abord l'exercice 7 :")
        for e in r.erreurs:
            print(f"  → {e}")
        return 1
    d = yaml.safe_load((TRAVAIL / "ex7_schema.yaml").read_text(encoding="utf-8"))
    p = {k: {**v, "facteur": verifier.mot(v["facteur"]), "protocole": verifier.mot(v["protocole"]),
             "identite_geree_par": verifier.mot(v["identite_geree_par"])} for k, v in d["populations"].items() if k in NOMS}
    t = ["# Schéma d'authentification cible du Groupement Alcyon", "", "Livrable fil rouge n° 3 · séance 3 · organisation fictive", "",
         "## Vue d'ensemble", "", "```mermaid", "flowchart LR", "  LDAP[(Annuaire<br>Alcyon)] --> IDP{{IDP-ALCYON<br>Keycloak}}",
         "  PART[Fournisseur d'identité<br>du partenaire] -. confiance .-> IDP"]
    for k, v in p.items():
        t.append(f"  {k}([{NOMS[k]}]) -- \"{FACTEURS[v['facteur']]}\" --> {'PART' if v['identite_geree_par'] == 'partenaire' else 'IDP'}")
    t += ["  IDP -- jeton OIDC --> A1[Portails et applications web]", "  IDP -- assertion SAML --> A2[Progiciels SAML]", "```", "",
          "## Qui se connecte comment", "", "| Population | Facteur | Protocole | Identité gérée par | Session max. | Pourquoi |", "|---|---|---|---|---|---|"]
    for k, v in p.items():
        t.append(f"| **{NOMS[k]}** | {FACTEURS[v['facteur']]} | {PROTOCOLES[v['protocole']]} | {GERANTS[v['identite_geree_par']]} | {duree(v['session_heures'])} | {cellule(v['pourquoi'])} |")
    m = d["mots_de_passe"]
    j = m["changement_tous_les_jours"]
    t += ["", "## Politique de mots de passe", "", f"- Longueur minimale : **{m['longueur_minimale']} caractères**",
          f"- Changement périodique : **{'non, seulement en cas de fuite' if not j else f'tous les {j} jours'}**", "- Liste noire des mots de passe connus ou volés : **oui**",
          f"- Raison : {cellule(m['pourquoi'])}", "", "## Applications qui n'acceptent que SAML", "", cellule(d["applications_saml"]), "", "## Couper un accès", ""]
    try:
        s = yaml.safe_load((TRAVAIL / "ex5_sessions.yaml").read_text(encoding="utf-8")) or {}
        etape = s.get("etape_a_ajouter")
    except yaml.YAMLError:
        etape = None
    k = etat.relire().get("realm") or {}
    t.append(f"Étape ajoutée au processus de départ (livrable n° 2) : {cellule(etape)}" if etape else "_Étape à ajouter au processus de départ : voir l'exercice 5._")
    if k:
        t += ["", f"Réglages testés : jeton d'accès de {k['accessTokenLifespan'] // 60} min, session de {k['ssoSessionMaxLifespan'] / 3600:g} h au plus, "
              f"{k['ssoSessionIdleTimeout'] // 60} min d'inactivité."]
    LIVRABLES.mkdir(exist_ok=True)
    (LIVRABLES / "schema-authentification.md").write_text("\n".join(t) + "\n", encoding="utf-8")
    print("Livrable produit : livrables/schema-authentification.md\nPour voir le schéma : ouvrez ce fichier dans la liste de gauche, dossier livrables (texte brut ? Bouton « Ouvrir en mode aperçu », en haut à droite).\nPensez à le pousser sur GitHub.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
