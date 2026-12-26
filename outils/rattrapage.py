#!/usr/bin/env python3
"""Charge la solution des exercices 1 à N que vous n'avez pas réussis (make rattrapage EX=3)."""
from __future__ import annotations

import shutil
import sys

import etat
import solutions
import verifier
from contexte import RACINE, TRAVAIL
from keycloak import ErreurKeycloak, Keycloak

RESTE = {1: "", 2: "Connectez-vous au portail avec pgarnier.", 3: "Déconnectez-vous du portail, puis reconnectez-vous avec ilefort.",
         4: "Connectez-vous au portail avec ilefort et enregistrez un code (make code, ou votre téléphone).",
         5: "Jouez make depart, puis révoquez la session de pgarnier (README, exercice 5).",
         6: "Connectez-vous avec nferrand, puis avec intrus (README, exercice 6).", 7: "Lancez make schema."}


def main() -> int:
    a = (sys.argv[1] if len(sys.argv) > 1 else "").upper()
    if a not in {*"1234567", "A", "B"}:
        print("Usage : make rattrapage EX=<1 à 7, A ou B>")
        return 1
    try:
        kc = Keycloak()
        if a in "AB":
            getattr(solutions, f"ex{a}")(kc)
            print(f"Configuration du parcours expert {a} chargée. Le test dans le navigateur reste à faire.")
            return 0
        sauvegarde = TRAVAIL / ".sauvegarde"
        a_faire = []
        for n in range(1, int(a) + 1):
            if getattr(verifier, f"ex{n}")(etat.photographier(kc)).ok:
                continue
            fn = getattr(solutions, f"ex{n}", None)
            if fn:
                fn(kc, True) if n in (1, 4) else fn(kc)
                print(f"  ↺ Exercice {n} : Keycloak configuré")
            for f in sorted((RACINE / "rattrapage").glob(f"ex{n}_*")):
                sauvegarde.mkdir(exist_ok=True)
                shutil.copyfile(TRAVAIL / f.name, sauvegarde / f.name)
                shutil.copyfile(f, TRAVAIL / f.name)
                print(f"  ↺ {f.name} chargé (votre version : travail/.sauvegarde/{f.name})")
            if RESTE[n] and not getattr(verifier, f"ex{n}")(etat.photographier(kc)).ok:
                a_faire.append(f"  Exercice {n} : {RESTE[n]}")
    except ErreurKeycloak as e:
        print(e)
        return 1
    print("\nOuvrez la console Keycloak pour voir ce qui a été réglé." + ("\nIl vous reste à faire dans le navigateur :\n" + "\n".join(a_faire) if a_faire else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
