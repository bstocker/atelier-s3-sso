"""Applique à Keycloak la configuration attendue de chaque exercice (utilisé par make rattrapage)."""
from __future__ import annotations

from contexte import ENV, PORTAIL_PUBLIC, RETOUR, KC_INTERNE, KC_PUBLIC, preparer_env
from keycloak import Keycloak
import logivia

R = "/alcyon"
LDAP = "org.keycloak.storage.UserStorageProvider"
MAPPER = "org.keycloak.storage.ldap.mappers.LDAPStorageMapper"
FLUX = "browser-mfa-paiements"
LISTE = lambda d: {k: [v] for k, v in d.items()}  # noqa: E731  (format des composants Keycloak)


def ex1(kc: Keycloak, repartir: bool = False) -> None:
    if kc.lire(R) is None:
        kc.creer("", {"realm": "alcyon", "enabled": True})
    realm = kc.lire(R)
    kc.modifier(R, {**realm, "internationalizationEnabled": True, "supportedLocales": ["fr"], "defaultLocale": "fr"})
    if repartir:
        for c in kc.composants("alcyon", LDAP):
            kc.supprimer(f"{R}/components/{c['id']}")
    if not kc.composants("alcyon", LDAP):
        kc.creer(f"{R}/components", {
            "name": "annuaire-alcyon", "providerId": "ldap", "providerType": LDAP, "parentId": realm["id"],
            "config": LISTE({
                "enabled": "true", "priority": "0", "vendor": "other", "connectionUrl": "ldap://localhost:1389",
                "bindDn": "uid=svc-keycloak,ou=Services,dc=alcyon,dc=example", "bindCredential": "lecture-demo", "authType": "simple",
                "startTls": "false", "useTruststoreSpi": "always", "connectionPooling": "true",
                "editMode": "READ_ONLY", "usersDn": "ou=Personnes,dc=alcyon,dc=example", "searchScope": "2",
                "usernameLDAPAttribute": "uid", "rdnLDAPAttribute": "uid", "uuidLDAPAttribute": "entryUUID",
                "userObjectClasses": "inetOrgPerson", "importEnabled": "true", "syncRegistrations": "false",
                "pagination": "false", "fullSyncPeriod": "-1", "changedSyncPeriod": "-1", "batchSizeForSync": "1000",
                "cachePolicy": "DEFAULT", "trustEmail": "false", "allowKerberosAuthentication": "false",
                "useKerberosForPasswordAuthentication": "false", "validatePasswordPolicy": "false", "usePasswordModifyExtendedOp": "false"})})
    ldap = kc.composants("alcyon", LDAP)[0]
    for m in kc.composants("alcyon", MAPPER, ldap["id"]):
        if m["config"].get("user.model.attribute") == ["firstName"] and m["config"]["ldap.attribute"] != ["givenName"]:
            m["config"]["ldap.attribute"] = ["givenName"]  # par défaut, Keycloak prend cn, le nom complet
            kc.modifier(f"{R}/components/{m['id']}", m)
    if not any(m["providerId"] == "group-ldap-mapper" for m in kc.composants("alcyon", MAPPER, ldap["id"])):
        kc.creer(f"{R}/components", {
            "name": "groupes", "providerId": "group-ldap-mapper", "providerType": MAPPER, "parentId": ldap["id"],
            "config": LISTE({
                "groups.dn": "ou=Groupes,dc=alcyon,dc=example", "group.name.ldap.attribute": "cn", "group.object.classes": "groupOfNames",
                "preserve.group.inheritance": "false", "ignore.missing.groups": "false", "membership.ldap.attribute": "member",
                "membership.attribute.type": "DN", "membership.user.ldap.attribute": "uid", "mode": "READ_ONLY",
                "user.roles.retrieve.strategy": "LOAD_GROUPS_BY_MEMBER_ATTRIBUTE", "memberof.ldap.attribute": "memberOf",
                "drop.non.existing.groups.during.sync": "false", "groups.path": "/"})})
    for m in kc.composants("alcyon", MAPPER, ldap["id"]):
        if m["providerId"] == "group-ldap-mapper":
            kc._appel("POST", f"{R}/user-storage/{ldap['id']}/mappers/{m['id']}/sync", params={"direction": "fedToKeycloak"})
    kc._appel("POST", f"{R}/user-storage/{ldap['id']}/sync", params={"action": "triggerFullSync"})


def ecrire_env(**valeurs: str) -> None:
    preparer_env()
    lignes = ENV.read_text(encoding="utf-8").splitlines()
    for k, v in valeurs.items():
        lignes = [f"{k}={v}" if l.startswith(f"{k}=") else l for l in lignes]
    ENV.write_text("\n".join(lignes) + "\n", encoding="utf-8")


def ex2(kc: Keycloak) -> None:
    corps = {"clientId": "portail-paiements", "name": "Portail Paiements", "enabled": True, "protocol": "openid-connect",
             "publicClient": False, "standardFlowEnabled": True, "implicitFlowEnabled": False, "directAccessGrantsEnabled": False,
             "serviceAccountsEnabled": False, "redirectUris": [RETOUR], "webOrigins": [], "rootUrl": "", "baseUrl": f"{PORTAIL_PUBLIC}/",
             "attributes": {"pkce.code.challenge.method": "S256", "post.logout.redirect.uris": f"{PORTAIL_PUBLIC}/"}}
    c = kc.client("alcyon", "portail-paiements")
    if c is None:
        kc.creer(f"{R}/clients", corps)
    else:
        kc.modifier(f"{R}/clients/{c['id']}", {**c, **corps, "attributes": {**c.get("attributes", {}), **corps["attributes"]}})
    c = kc.client("alcyon", "portail-paiements")
    ecrire_env(CLIENT_SECRET=kc.lire(f"{R}/clients/{c['id']}/client-secret")["value"])


def ex3(kc: Keycloak) -> None:
    c = kc.client("alcyon", "portail-paiements")
    chemin = f"{R}/clients/{c['id']}/protocol-mappers/models"
    for m in kc.lire(chemin) or []:
        if m["protocolMapper"] == "oidc-group-membership-mapper":
            kc.supprimer(f"{chemin}/{m['id']}")
    kc.creer(chemin, {"name": "groupes", "protocol": "openid-connect", "protocolMapper": "oidc-group-membership-mapper",
                      "config": {"claim.name": "groups", "full.path": "false", "id.token.claim": "true", "access.token.claim": "true",
                                 "userinfo.token.claim": "true", "introspection.token.claim": "true"}})


def executions(kc: Keycloak, flux: str) -> list[dict]:
    return kc.lire(f"{R}/authentication/flows/{flux}/executions") or []


def supprimer_flux(kc: Keycloak, alias: str) -> None:
    kc.modifier(R, {**kc.lire(R), "browserFlow": "browser"})
    for f in kc.lire(f"{R}/authentication/flows"):
        if f["alias"] == alias:
            kc.supprimer(f"{R}/authentication/flows/{f['id']}")


def ex4(kc: Keycloak, repartir: bool = False) -> None:
    if repartir:
        supprimer_flux(kc, FLUX)
    if kc.lire(f"{R}/roles/mfa-obligatoire") is None:
        kc.creer(f"{R}/roles", {"name": "mfa-obligatoire", "description": "Second facteur exigé à la connexion"})
    role = kc.lire(f"{R}/roles/mfa-obligatoire")
    g = next(x for x in kc.lire(f"{R}/groups", search="GRP-SAP-PAIEMENTS") if x["name"] == "GRP-SAP-PAIEMENTS")
    kc.creer(f"{R}/groups/{g['id']}/role-mappings/realm", [role])
    if not any(f["alias"] == FLUX for f in kc.lire(f"{R}/authentication/flows")):
        kc.creer(f"{R}/authentication/flows/browser/copy", {"newName": FLUX})
        sous = f"{FLUX} Browser - Conditional 2FA"
        chemin = f"{R}/authentication/flows/{FLUX}/executions"
        loc = kc.creer(f"{R}/authentication/flows/{sous}/executions/execution", {"provider": "conditional-user-role"})
        ident = loc.rsplit("/", 1)[1]
        kc.creer(f"{R}/authentication/executions/{ident}/config",
                 {"alias": "role-mfa", "config": {"condUserRole": "mfa-obligatoire", "negate": "false"}})
        dans = False
        for e in executions(kc, FLUX):
            if e["displayName"].endswith("Browser - Conditional 2FA"):
                dans = True
                continue
            if not dans:
                continue
            voulu = {"conditional-user-role": "REQUIRED", "conditional-user-configured": "DISABLED", "auth-otp-form": "REQUIRED"}.get(e.get("providerId"))
            if voulu and e["requirement"] != voulu:
                kc.modifier(chemin, {**e, "requirement": voulu})
    kc.modifier(R, {**kc.lire(R), "browserFlow": FLUX})


def ex5(kc: Keycloak) -> None:
    kc.modifier(R, {**kc.lire(R), "accessTokenLifespan": 120, "ssoSessionIdleTimeout": 1800, "ssoSessionMaxLifespan": 28800})


def ex6(kc: Keycloak) -> None:
    config = kc.creer(f"{R}/identity-provider/import-config",
                      {"providerId": "oidc", "fromUrl": f"{KC_INTERNE}/realms/logivia/.well-known/openid-configuration"})
    corps = {"alias": "logivia", "displayName": "Logivia (partenaire)", "providerId": "oidc", "enabled": True, "trustEmail": False,
             "storeToken": False, "linkOnly": False, "firstBrokerLoginFlowAlias": "first broker login",
             "config": {**config, "clientId": "courtage-alcyon", "clientSecret": logivia.SECRET, "clientAuthMethod": "client_secret_post",
                        "syncMode": "FORCE", "pkceEnabled": "true", "pkceMethod": "S256"}}
    if kc.lire(f"{R}/identity-provider/instances/logivia") is None:
        kc.creer(f"{R}/identity-provider/instances", corps)
    else:
        kc.modifier(f"{R}/identity-provider/instances/logivia", {**kc.lire(f"{R}/identity-provider/instances/logivia"), **corps})
    if not kc.lire(f"{R}/groups", search="PARTENAIRE-LOGIVIA"):
        kc.creer(f"{R}/groups", {"name": "PARTENAIRE-LOGIVIA"})
    chemin = f"{R}/identity-provider/instances/logivia/mappers"
    for m in kc.lire(chemin) or []:
        if m["identityProviderMapper"] == "oidc-hardcoded-group-idp-mapper":
            kc.supprimer(f"{chemin}/{m['id']}")
    kc.creer(chemin, {"name": "groupe-logivia", "identityProviderAlias": "logivia", "identityProviderMapper": "oidc-hardcoded-group-idp-mapper",
                      "config": {"syncMode": "FORCE", "group": "/PARTENAIRE-LOGIVIA"}})


RENFORCE = "browser-renforce"


def exA(kc: Keycloak) -> None:
    """Step-up : le mot de passe suffit pour entrer, le code n'est demandé qu'au moment sensible."""
    supprimer_flux(kc, RENFORCE)
    base = f"{R}/authentication/flows"
    kc.creer(base, {"alias": RENFORCE, "providerId": "basic-flow", "topLevel": True, "builtIn": False})

    def exiger(flux: str, cherche: str, exigence: str) -> dict:
        e = next(x for x in executions(kc, flux) if cherche in (x.get("providerId"), x["displayName"]))
        kc.modifier(f"{base}/{flux}/executions", {**e, "requirement": exigence})
        return e

    kc.creer(f"{base}/{RENFORCE}/executions/execution", {"provider": "auth-cookie"})
    kc.creer(f"{base}/{RENFORCE}/executions/flow", {"alias": "formulaires", "type": "basic-flow", "provider": "registration-page-form"})
    exiger(RENFORCE, "auth-cookie", "ALTERNATIVE")
    exiger(RENFORCE, "formulaires", "ALTERNATIVE")
    for niveau, etape, duree in ((1, "auth-username-password-form", 28800), (2, "auth-otp-form", 0)):
        nom = f"niveau-{niveau}"
        kc.creer(f"{base}/formulaires/executions/flow", {"alias": nom, "type": "basic-flow", "provider": "registration-page-form"})
        exiger(RENFORCE, nom, "CONDITIONAL")
        loc = kc.creer(f"{base}/{nom}/executions/execution", {"provider": "conditional-level-of-authentication"})
        kc.creer(f"{R}/authentication/executions/{loc.rsplit('/', 1)[1]}/config",
                 {"alias": f"loa-{niveau}", "config": {"loa-condition-level": str(niveau), "loa-max-age": str(duree)}})
        kc.creer(f"{base}/{nom}/executions/execution", {"provider": etape})
        exiger(nom, "conditional-level-of-authentication", "REQUIRED")
        exiger(nom, etape, "REQUIRED")
    realm = kc.lire(R)
    kc.modifier(R, {**realm, "browserFlow": RENFORCE,
                    "attributes": {**realm.get("attributes", {}), "acr.loa.map": '{"simple":1,"renforce":2}'}})
    ecrire_env(STEP_UP="oui")


def exB(kc: Keycloak) -> None:
    kc.modifier(R, {**kc.lire(R), "webAuthnPolicyPasswordlessPasskeysEnabled": True})
