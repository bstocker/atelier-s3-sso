# Atelier S3 : commandes utiles (tapez `make` pour l'aide)
PY ?= python3
EX ?=
CLE ?=

.PHONY: aide demarrer liens public zero check jeton falsifier code depart retour schema rattrapage

aide:
	@echo "make demarrer          démarre l'annuaire, Keycloak et le portail (automatique à l'ouverture)"
	@echo "make liens             affiche les adresses de la console et du portail"
	@echo "make public            rend ces deux adresses publiques (automatique au démarrage)"
	@echo "make check             vérifie tous les exercices (EX=3 pour un seul)"
	@echo "make jeton             affiche les jetons reçus par le portail (exercice 3)"
	@echo "make falsifier         essaie de tricher avec un jeton modifié (exercice 3)"
	@echo "make code CLE=\"...\"    calcule le code à 6 chiffres, sans téléphone (exercice 4)"
	@echo "make depart            joue le départ de Paul Garnier ; make retour l'annule (exercice 5)"
	@echo "make schema            produit livrables/schema-authentification.md (exercice 7)"
	@echo "make rattrapage EX=3   charge la solution des exercices 1 à 3 pour continuer"
	@echo "make zero              efface tout et repart de l'état initial"

demarrer:
	@$(PY) outils/serveur.py demarrer

liens:
	@$(PY) outils/serveur.py liens

public:
	@$(PY) outils/serveur.py public

zero:
	@$(PY) outils/serveur.py zero

check:
	@$(PY) outils/verifier.py $(EX)

jeton:
	@$(PY) outils/jeton.py

falsifier:
	@$(PY) outils/jeton.py falsifier

code:
	@$(PY) outils/code.py "$(CLE)"

depart:
	@$(PY) outils/depart.py

retour:
	@$(PY) outils/depart.py retour

schema:
	@$(PY) outils/schema.py

rattrapage:
	@$(PY) outils/rattrapage.py $(EX)
