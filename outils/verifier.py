#!/usr/bin/env python3
"""Vérification automatique de l'atelier S3 (authentification, SSO, fédération).

    python outils/verifier.py        # tous les exercices, sur VOTRE Keycloak
    python outils/verifier.py 3      # seulement l'exercice 3
    python outils/verifier.py --ci   # sur la photo travail/etat-keycloak.json ; code retour 1 si un exercice échoue

La vérification lit votre configuration, elle ne la modifie jamais.
"""
from __future__ import annotations

import sys
import unicodedata

import yaml

import etat
from contexte import LIVRABLES, TRAVAIL
from keycloak import ErreurKeycloak, Keycloak

VERT, ROUGE, JAUNE, GRIS, GRAS, FIN = "\033[32m", "\033[31m", "\033[33m", "\033[90m", "\033[1m", "\033[0m"


class Resultat:
    def __init__(self) -> None:
        self.erreurs: list[str] = []
        self.infos: list[str] = []

    def err(self, m: str) -> None:
        self.erreurs.append(m)

    def info(self, m: str) -> None:
        self.infos.append(m)

    def verifie(self, condition, message: str) -> bool:
        if not condition:
            self.err(message)
        return bool(condition)

    @property
    def ok(self) -> bool:
        return not self.erreurs


def charger_yaml(nom: str, r: Resultat) -> dict | None:
    try:
        d = yaml.safe_load((TRAVAIL / nom).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except yaml.YAMLError as e:
        m = getattr(e, "problem_mark", None)
        ou = f" (vers la ligne {m.line + 1})" if m else ""
        r.err(f"travail/{nom} n'est pas un YAML valide{ou}. Vérifiez l'indentation (2 espaces) et les « : ».")
        return None


def vide(v) -> bool:
    return v is None or (isinstance(v, str) and not v.strip())


def mot(v) -> str:
    """Minuscules, sans accents. « oui » et « non » sans guillemets sont lus comme True et False par certains outils."""
    if isinstance(v, bool):
        return "oui" if v else "non"
    t = unicodedata.normalize("NFD", str(v or "").strip().lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def nombre(v) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def dn(v: str) -> str:
    return ",".join(x.strip().lower() for x in str(v or "").split(","))


def realm_present(e: dict, r: Resultat) -> bool:
    return r.verifie(e.get("realm"), "Le realm « alcyon » n'existe pas encore. Son nom s'écrit en minuscules.")


def connexions(e: dict, uid: str = "") -> list[dict]:
    return [x for x in e.get("portail", []) if x["evenement"] == "connexion" and (not uid or x.get("uid") == uid)]


# --------------------------------------------------------------------------- exercices

def ex1(e: dict) -> Resultat:
    r = Resultat()
    if not realm_present(e, r):
        return r
    if not r.verifie(e["ldap"], "Aucun annuaire raccordé : User federation → Add Ldap provider."):
        return r
    c = next((x for x in e["ldap"] if "personnes" in dn(x.get("usersDn"))), e["ldap"][0])
    r.verifie(c.get("connectionUrl", "").rstrip("/") == "ldap://localhost:1389", f"Connection URL : « {c.get('connectionUrl')} » au lieu de ldap://localhost:1389.")
    lien = dn(c.get("bindDn"))
    if lien.startswith("cn=admin"):
        r.err("Bind DN : Keycloak n'a pas besoin du compte administrateur de l'annuaire. Utilisez uid=svc-keycloak, qui sait seulement lire.")
    else:
        r.verifie(lien == "uid=svc-keycloak,ou=services,dc=alcyon,dc=example", f"Bind DN : « {c.get('bindDn')} » n'est pas le dn de svc-keycloak.")
    r.verifie(c.get("editMode") == "READ_ONLY", f"Edit mode : {c.get('editMode')} au lieu de READ_ONLY. L'annuaire reste la référence, Keycloak ne l'écrit pas.")
    if not r.verifie(dn(c.get("usersDn")) == "ou=personnes,dc=alcyon,dc=example",
                     f"Users DN : « {c.get('usersDn')} » au lieu de ou=Personnes,dc=alcyon,dc=example. Plus haut dans l'arbre, vous importeriez les comptes de service et les comptes désactivés."):
        return r
    r.verifie(c.get("usernameLDAPAttribute") == "uid", "Username LDAP attribute : uid attendu.")
    r.verifie(e["utilisateurs"]["annuaire"] >= 20, f"{e['utilisateurs']['annuaire']} compte(s) importé(s) de l'annuaire. Ouvrez votre annuaire dans User federation, puis Action → Sync all users.")
    prenom = next((m for m in c["mappers"] if m.get("user.model.attribute") == "firstName"), {})
    r.verifie(prenom.get("ldap.attribute", "").lower() == "givenname", "Prénom : dans l'onglet Mappers, ouvrez « first name » et remplacez cn par givenName. Sinon, le portail affiche « Paul Garnier Garnier ».")
    g = next((m for m in c["mappers"] if m["type"] == "group-ldap-mapper"), None)
    if r.verifie(g, "Les groupes manquent : onglet Mappers → Add mapper, type group-ldap-mapper."):
        r.verifie(dn(g.get("groups.dn")) == "ou=groupes,dc=alcyon,dc=example", f"LDAP Groups DN : « {g.get('groups.dn')} » au lieu de ou=Groupes,dc=alcyon,dc=example.")
        r.verifie(g.get("mode") == "READ_ONLY", "Mapper de groupes, Mode : READ_ONLY attendu.")
        r.verifie("GRP-SAP-PAIEMENTS" in e["groupes"], "Les groupes ne sont pas encore importés : ouvrez le mapper, puis Action → Sync LDAP groups to Keycloak.")
    if r.ok:
        r.info(f"{e['utilisateurs']['annuaire']} personnes et {len([x for x in e['groupes'] if x.startswith('GRP-')])} groupes. Aucun mot de passe n'a été copié : Keycloak interroge l'annuaire à chaque connexion.")
    return r


def ex2(e: dict) -> Resultat:
    r = Resultat()
    if not realm_present(e, r):
        return r
    c = e["client"]
    if not r.verifie(c, "Aucun client « portail-paiements » dans le realm alcyon. Vérifiez le realm affiché en haut à gauche."):
        return r
    r.verifie(not c["publicClient"], "Client authentication doit être sur On : le portail est un serveur, il sait garder un secret.")
    r.verifie(c["standardFlowEnabled"], "Cochez Standard flow : c'est le flux « code d'autorisation ».")
    r.verifie(not c["implicitFlowEnabled"], "Décochez Implicit flow : ce flux expose les jetons dans l'adresse, il est abandonné.")
    r.verifie(not c["directAccessGrantsEnabled"], "Décochez Direct access grants : sinon le portail pourrait recevoir le mot de passe lui-même.")
    voulu, uris = e["attendu"]["retour"], c["redirectUris"] or []
    if any("*" in u for u in uris):
        r.err(f"Valid redirect URIs contient une étoile (*) : un code pourrait être envoyé ailleurs. Écrivez l'adresse exacte : {voulu}")
    elif voulu not in uris:
        r.err(f"Valid redirect URIs : il manque l'adresse exacte {voulu}")
    r.verifie(c["pkce"] == "S256", "PKCE : onglet Settings, partie Capability config, mettez Require PKCE sur On et laissez PKCE Method sur S256.")
    if not connexions(e):
        r.err("La configuration est à relire ou à tester : personne ne s'est encore connecté au portail. Ouvrez-le et connectez-vous avec pgarnier.")
    if r.ok:
        r.info("Le portail n'a jamais vu le mot de passe. Regardez la page « Coulisses » pour suivre les cinq étapes.")
    return r


def ex3(e: dict) -> Resultat:
    r = Resultat()
    d = charger_yaml("ex3_jeton.yaml", r)
    if d is None or not realm_present(e, r):
        return r
    r.verifie(mot(d.get("champ_emetteur")) == "iss", "Q1 : dans make jeton, cherchez la ligne marquée « émetteur » et recopiez le nom du champ, à gauche (3 lettres).")
    r.verifie(mot(d.get("destinataire_id_token")) == "portail-paiements", "Q2 : dans le premier jeton (ID TOKEN), cherchez la ligne aud et recopiez sa valeur, à droite.")
    n = nombre(d.get("duree_acces_minutes"))
    durees = {round(x["duree"] / 60, 1) for x in connexions(e)} | {5.0}
    r.verifie(n is not None and any(abs(n - x) <= 0.2 for x in durees), "Q3 : prenez l'access token, calculez exp - iat, puis divisez par 60. Un nombre, sans unité.")
    r.verifie(mot(d.get("cle_necessaire_pour_lire")) == "non", "Q4 : make jeton a-t-il demandé une clé ? Un jeton signé n'est pas un jeton chiffré.")
    r.verifie(mot(d.get("jeton_falsifie_accepte")) == "non", "Q5 a) : relisez la réponse du portail au jeton n° 2, après make falsifier. 401 veut dire refusé.")
    controle = mot(d.get("controle_qui_arrete"))
    if "none" in controle or "algorithme" in controle:
        r.err("Q5 b) : c'est la réponse au jeton n° 3. La question porte sur le n° 2 : lisez le motif juste au-dessus.")
    else:
        r.verifie("signature" in controle, "Q5 b) : lisez le motif affiché sous le jeton n° 2 et recopiez le premier mot.")
    s = d.get("saml") or {}
    for cle, balise in (("iss", "issuer"), ("aud", "audience"), ("groups", "attribute")):
        r.verifie(mot(s.get(cle)).replace("saml:", "").strip("<>") == balise, f"Q6, {cle} : cherchez dans docs/assertion-saml.xml la balise qui contient la même information.")
    c = e["client"] or {"mappers": []}
    m = next((x for x in c["mappers"] if x["type"] == "oidc-group-membership-mapper"), None)
    if r.verifie(m, "Le jeton ne contient pas les groupes : client portail-paiements → Client scopes → portail-paiements-dedicated → Configure a new mapper → Group Membership."):
        r.verifie(m["claim.name"] == "groups", f"Token Claim Name : « {m['claim.name']} » au lieu de groups.")
        r.verifie(m["full.path"] == "false", "Full group path doit être sur Off : le portail attend GRP-SAP-PAIEMENTS, pas /GRP-SAP-PAIEMENTS.")
        r.verifie(m["access.token.claim"] == "true", "Add to access token doit être sur On : c'est l'access token que lit le portail.")
        r.verifie(any(x.get("groupes") for x in connexions(e)), "Le mapper est prêt. Déconnectez-vous du portail puis reconnectez-vous : les jetons déjà émis ne changent pas.")
    if r.ok:
        r.info("Avez-vous essayé kbenali ? Il est acheteur et peut valider des virements : le SSO transmet fidèlement les droits de l'annuaire, erreurs comprises (séance 4).")
    return r


def ex4(e: dict) -> Resultat:
    r = Resultat()
    if not realm_present(e, r):
        return r
    f = e["flux"]
    types = {x["type"]: x for x in f}
    r.verifie(e["realm"]["browserFlow"] != "browser", "Le flux d'origine est toujours actif : dans votre copie, Action → Bind flow → Browser flow.")
    r.verifie("mfa-obligatoire" in (e["groupes"].get("GRP-SAP-PAIEMENTS") or []), "Le groupe GRP-SAP-PAIEMENTS n'a pas le rôle mfa-obligatoire : Groups → GRP-SAP-PAIEMENTS → Role mapping → Assign role.")
    loa = "conditional-level-of-authentication" in types  # variante du parcours expert A
    cond = types.get("conditional-user-role")
    if not loa and e["realm"]["browserFlow"] != "browser":
        if r.verifie(cond, "Le sous-flux « Conditional 2FA » n'a pas de condition de rôle : + → Add condition → Condition - user role."):
            r.verifie(cond["exigence"] == "REQUIRED", "Condition - user role doit être sur Required.")
            r.verifie("mfa-obligatoire" in (cond.get("config") or {}).get("condUserRole", ""), "Condition - user role : ouvrez sa roue dentée et choisissez le rôle mfa-obligatoire.")
            r.verifie((cond.get("config") or {}).get("negate") != "true", "Condition - user role : Negate output doit rester sur Off.")
        otp = types.get("auth-otp-form")
        r.verifie(otp and otp["exigence"] == "REQUIRED", "OTP Form doit être sur Required. Sur Alternative, une personne sans code enregistré passerait sans second facteur.")
        dans, configure = False, None
        for x in f:
            if x["type"] == "sous-flux":
                dans = "2FA" in x["nom"]
            elif dans and x["type"] == "conditional-user-configured":
                configure = x
        r.verifie(not configure or configure["exigence"] == "DISABLED", "Dans « Conditional 2FA », passez Condition - user configured sur Disabled : elle dispense de code ceux qui n'en ont pas enregistré.")
    r.verifie(e["otp"], "Personne n'a encore enregistré de code. Connectez-vous au portail avec ilefort, dans une fenêtre privée, et suivez l'écran."
              if r.erreurs else "Vos réglages sont bons, mais personne n'a encore enregistré de code. Connectez-vous au portail avec ilefort, dans une fenêtre privée, et suivez l'écran.")
    r.verifie(connexions(e, "ilefort"), "ilefort ne s'est pas encore connectée au portail.")
    if r.ok:
        r.info("pgarnier se connecte toujours avec son seul mot de passe : le second facteur suit le risque, pas la personne.")
    return r


def ex5(e: dict) -> Resultat:
    r = Resultat()
    d = charger_yaml("ex5_sessions.yaml", r)
    if d is None or not realm_present(e, r):
        return r
    k = e["realm"]
    acces, idle, maxi = k["accessTokenLifespan"], k["ssoSessionIdleTimeout"], k["ssoSessionMaxLifespan"]
    r.verifie(acces == 120, f"Access Token Lifespan : {acces // 60} min au lieu de 2 min (Realm settings → Tokens).")
    r.verifie(idle <= 1800, f"SSO Session Idle : {idle // 60} min. Restez à 30 minutes ou moins.")
    r.verifie(maxi == 8 * 3600, f"SSO Session Max : {maxi / 3600:g} h au lieu de 8 h, une journée de travail (Realm settings → Sessions).")
    evs = e.get("portail", [])
    depart = next((i for i, x in enumerate(evs) if x["evenement"] == "depart"), None)
    if not r.verifie(depart is not None, "Le départ n'a pas été joué : make depart (après avoir connecté pgarnier au portail)."):
        return r
    refus = [x for x in evs if x["evenement"] == "renouvellement_refuse" and x.get("uid") == "pgarnier"]
    r.verifie(refus, "La session de pgarnier n'a pas encore été coupée sur le portail : révoquez-la dans la console, attendez 2 minutes, rechargez le portail.")
    r.verifie(mot(d.get("nouvelle_connexion_possible")) == "non", "Q1 : essayez dans une fenêtre privée. Le compte est verrouillé dans l'annuaire, et Keycloak interroge l'annuaire pour chaque mot de passe.")
    r.verifie(mot(d.get("session_ouverte_coupee")) == "non", "Q2 : c'est contre-intuitif. Relisez le portail après make depart, sans avoir révoqué la session.")
    r.verifie(nombre(d.get("pire_cas_sans_revocation_heures")) == 8, "Q3 : s'il reste actif, seule la durée MAXIMALE de la session l'arrête. Un nombre d'heures.")
    r.verifie(nombre(d.get("pire_cas_apres_revocation_minutes")) == 2, "Q4 : le portail garde un jeton d'accès déjà émis. Combien de minutes vit-il ?")
    r.verifie(not vide(d.get("etape_a_ajouter")), "Q5 : écrivez l'étape à ajouter au processus de départ.")
    if r.ok:
        r.info("Un compte coupé n'est pas une session coupée : c'est la question laissée ouverte en séance 2.")
    return r


def ex6(e: dict) -> Resultat:
    r = Resultat()
    d = charger_yaml("ex6_federation.yaml", r)
    if d is None or not realm_present(e, r):
        return r
    i = next((x for x in e["idp"] if x["alias"] == "logivia"), None)
    if not i:
        autres = ", ".join(x["alias"] for x in e["idp"])
        r.err("Aucun fournisseur d'identité avec l'alias logivia." + (f" Trouvé : {autres}. L'alias fait partie de l'adresse de retour, il doit être exact." if autres else ""))
        return r
    r.verifie(i["actif"], "Le fournisseur logivia est désactivé.")
    r.verifie(i["validateSignature"] == "true", "Validate Signatures doit être sur On : sans elle, n'importe qui peut fabriquer un jeton Logivia.")
    r.verifie(not i["trustEmail"], "Trust Email doit rester sur Off : c'est Logivia qui écrit cette adresse, pas vous.")
    m = next((x for x in i["mappers"] if x["type"] == "oidc-hardcoded-group-idp-mapper"), None)
    if r.verifie(m, "Il manque le mapper qui range les arrivants dans un groupe : onglet Mappers → Add mapper → Hardcoded Group."):
        r.verifie("PARTENAIRE-LOGIVIA" in (m["groupe"] or ""), f"Groupe du mapper : « {m['groupe']} » au lieu de PARTENAIRE-LOGIVIA.")
        r.verifie("GRP-SAP" not in (m["groupe"] or ""), "Un partenaire ne reçoit pas de droits SAP.")
    nora = next((x for x in e["partenaires"] if x["uid"] == "nferrand"), None)
    if r.verifie(nora, "Nora Ferrand n'est pas encore venue : portail → bouton Logivia → nferrand / Logivia-2027!"):
        r.verifie("PARTENAIRE-LOGIVIA" in nora["groupes"], "nferrand est arrivée avant le mapper. Reconnectez-la, avec Sync mode override : Force dans le mapper.")
    r.verifie(not any(x["annuaire"] for x in e["partenaires"]), "Un compte Logivia est relié à un compte de l'annuaire Alcyon : supprimez ce lien (Users → Identity provider links).")
    r.verifie(mot(d.get("qui_verifie_le_mot_de_passe")) == "logivia", "Q1 : regardez l'adresse de la page où Nora tape son mot de passe.")
    r.verifie(mot(d.get("qui_coupe_le_compte")) == "logivia", "Q2 : qui apprend son départ en premier ?")
    r.verifie(mot(d.get("intrus_devient_directrice")) == "non", "Q3 : après la connexion d'intrus, le portail a-t-il affiché le nom de Claire Moreau ?")
    r.verifie(not vide(d.get("protection_observee")), "Q4 : décrivez en une phrase ce que Keycloak demande.")
    if r.ok:
        r.info("Le partenaire garantit QUI est la personne. Alcyon décide seul de CE QU'elle peut faire.")
    return r


FACTEURS = {"mot_de_passe", "mot_de_passe_totp", "passkey", "badge_pin", "secret_machine"}
PROTOCOLES, GERANTS = {"oidc", "saml", "client_credentials"}, {"alcyon", "partenaire", "adherent"}
POPULATIONS = ("siege", "paiements", "administrateurs", "caisse", "logivia", "assistant_ia")


def ex7(e: dict) -> Resultat:
    r = Resultat()
    d = charger_yaml("ex7_schema.yaml", r)
    if d is None:
        return r
    pops = d.get("populations") or {}
    for nom in POPULATIONS:
        p = pops.get(nom) or {}
        vides = [k for k in ("facteur", "protocole", "identite_geree_par", "session_heures", "pourquoi") if vide(p.get(k))]
        if vides:
            r.err(f"{nom} : à remplir → {', '.join(vides)}.")
            continue
        f, pr, g, h = mot(p["facteur"]), mot(p["protocole"]), mot(p["identite_geree_par"]), nombre(p["session_heures"])
        r.verifie(f in FACTEURS, f"{nom} : facteur à choisir parmi {', '.join(sorted(FACTEURS))}.")
        r.verifie(pr in PROTOCOLES, f"{nom} : protocole à choisir parmi oidc, saml, client_credentials.")
        r.verifie(g in GERANTS, f"{nom} : identite_geree_par vaut alcyon, partenaire ou adherent.")
        if not r.verifie(h is not None and h > 0, f"{nom} : session_heures est un nombre d'heures (0.5 = 30 minutes)."):
            continue
        if nom in ("paiements", "administrateurs"):
            r.verifie(f in ("mot_de_passe_totp", "passkey"), f"{nom} : un seul facteur ne suffit pas pour ce niveau de risque.")
            r.verifie(h <= 10, f"{nom} : {h:g} h de session, c'est plus qu'une journée de travail.")
        if nom == "administrateurs" and f == "mot_de_passe_totp":
            r.info("administrateurs : un code TOTP peut être hameçonné en direct. Une passkey ou une clé FIDO2 résiste à ce scénario.")
        if nom == "logivia":
            r.verifie(g == "partenaire", "logivia : si Alcyon gère ces comptes, qui signalera les départs ? (exercice 6)")
        if nom == "assistant_ia":
            r.verifie(pr == "client_credentials", "assistant_ia : personne n'est devant l'écran. Quel flux est prévu pour une application seule ?")
            r.verifie(f == "secret_machine", "assistant_ia : un programme n'a ni téléphone ni badge.")
        elif f in FACTEURS:
            r.verifie(f != "secret_machine" and pr != "client_credentials", f"{nom} : ce sont des personnes, pas un programme.")
    m = d.get("mots_de_passe") or {}
    n, j = nombre(m.get("longueur_minimale")), nombre(m.get("changement_tous_les_jours"))
    if r.verifie(n is not None, "mots_de_passe : longueur_minimale est un nombre de caractères."):
        r.verifie(n >= 8, "mots_de_passe : moins de 8 caractères, c'est sous le minimum du NIST, même avec un second facteur.")
        if n < 15 and any(mot((pops.get(x) or {}).get("facteur")) == "mot_de_passe" for x in POPULATIONS):
            r.err("mots_de_passe : une population n'a que le mot de passe. Il faut alors au moins 15 caractères (NIST SP 800-63B-4).")
    if r.verifie(j is not None, "mots_de_passe : changement_tous_les_jours est un nombre (0 = pas de changement périodique).") and j:
        r.info("Changement périodique : le NIST l'exclut, sauf fuite. L'ANSSI le garde pour les seuls comptes à privilèges (1 à 3 ans).")
    r.verifie(mot(m.get("liste_noire")) == "oui", "mots_de_passe : la liste noire est exigée par le NIST. C'est elle qui bloque « Alcyon2027! ».")
    r.verifie(not vide(m.get("pourquoi")), "mots_de_passe : expliquez votre choix (champ pourquoi).")
    r.verifie(not vide(d.get("applications_saml")), "applications_saml : une phrase suffit.")
    if r.ok:
        r.info("Lancez maintenant : make schema. C'est votre livrable fil rouge n° 3.")
    return r


def bonus_a(e: dict) -> Resultat:
    r = Resultat()
    if not realm_present(e, r):
        return r
    r.verifie(any(x["type"] == "conditional-level-of-authentication" for x in e["flux"]), "Le flux actif n'a pas de condition « Level of Authentication ».")
    r.verifie("renforce" in (e["realm"].get("acr_loa") or ""), "ACR to LoA Mapping : associez renforce au niveau 2 (Realm settings → General).")
    gros = [x for x in e.get("portail", []) if x["evenement"] == "virement_valide" and x["montant"] >= 100_000]
    r.verifie(any(x.get("acr") == "renforce" for x in gros), "Aucun virement de plus de 100 000 € validé avec acr = renforce. Mettez STEP_UP=oui dans .env, puis essayez V-1043.")
    return r


def bonus_b(e: dict) -> Resultat:
    r = Resultat()
    if not realm_present(e, r):
        return r
    r.verifie(e["realm"].get("webAuthnPolicyPasswordlessPasskeysEnabled"), "Passkeys désactivées : Authentication → Policies → Webauthn Passwordless Policy → Enable Passkeys.")
    r.verifie(e["passkeys"], "Aucune passkey enregistrée. Demandez-la à ncherif, puis connectez-vous au portail avec son compte (README, parcours expert B).")
    return r


def bonus_c(e: dict) -> Resultat:
    r = Resultat()
    f = LIVRABLES / "comparaison-ping-keycloak.md"
    texte = f.read_text(encoding="utf-8") if f.exists() else ""
    cases = [l.strip().strip("|").split("|")[1:3] for l in texte.splitlines() if l.startswith("|") and not l.startswith("|---")][1:]
    r.verifie(len(cases) >= 6 and all(c.strip() for l in cases for c in l), "Complétez toutes les cases de livrables/comparaison-ping-keycloak.md.")
    return r


EXERCICES = [
    ("1", "Raccorder Keycloak à l'annuaire", ex1, True),
    ("2", "Brancher le portail en OpenID Connect", ex2, True),
    ("3", "Lire le jeton et y mettre les droits", ex3, True),
    ("4", "Exiger un second facteur pour payer", ex4, True),
    ("5", "Couper un accès, vraiment", ex5, True),
    ("6", "Fédérer un partenaire", ex6, True),
    ("7", "Le schéma d'authentification cible", ex7, True),
    ("A", "Expert : authentification renforcée (step-up)", bonus_a, False),
    ("B", "Expert : passkeys", bonus_b, False),
    ("C", "Expert : comparer Ping AM et Keycloak", bonus_c, False),
]


def main(argv: list[str]) -> int:
    ci = "--ci" in argv
    choix = [a.upper() for a in argv if not a.startswith("--")]
    if choix and choix[0] not in {x[0] for x in EXERCICES}:
        print("Usage : make check EX=<1 à 7, A, B ou C>")
        return 1
    if ci:
        e = etat.relire()
    else:
        try:
            e = etat.photographier(Keycloak())
        except ErreurKeycloak as x:
            print(x)
            return 1
        etat.enregistrer(e)
    print(f"\n{GRAS}Atelier S3 : la porte d'entrée du Groupement Alcyon{FIN}\n")
    reussis, premier = 0, None
    for num, titre, fn, socle in EXERCICES:
        if choix and num not in choix:
            continue
        res = fn(e)
        if res.ok:
            reussis += socle
            print(f" {VERT}✔{FIN} Exercice {num} : {titre}")
        elif not socle and not choix:
            print(f" {GRIS}○ Exercice {num} : {titre}{FIN}")
            continue
        else:
            couleur = ROUGE if socle else JAUNE
            print(f" {couleur}✘{FIN} Exercice {num} : {titre}")
            if premier and not choix:
                print(f"   {GRIS}(terminez d'abord l'exercice {premier}){FIN}")
                continue
            premier = premier or num
            for m in res.erreurs[:6]:
                print(f"   {couleur}→{FIN} {m}")
            if len(res.erreurs) > 6:
                print(f"   {GRIS}... et {len(res.erreurs) - 6} autre(s) point(s){FIN}")
        for m in res.infos:
            print(f"   {GRIS}{m}{FIN}")
    if not choix:
        total = sum(1 for x in EXERCICES if x[3])
        print(f"\n Progression : {'█' * reussis}{'░' * (total - reussis)} {reussis}/{total}")
        if premier:
            print(f" Bloqué ? {GRIS}make rattrapage EX={premier}{FIN} charge une solution pour continuer.\n")
        else:
            print(f" {VERT}Socle terminé.{FIN} Enregistrez (git push), puis choisissez un parcours expert.\n")
    else:
        print()
    if ci:
        return 0 if reussis == sum(1 for x in EXERCICES if x[3]) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
