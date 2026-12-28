# Atelier S3 : authentification, SSO et fédération

**Formation Cybersécurité avancée · Séance 3 · Authentification, SSO et fédération**

L'annuaire du **Groupement Alcyon** est propre depuis la séance 2. Mais la trésorerie valide toujours 1,2 milliard d'euros de
virements par mois avec un simple mot de passe, et chaque application demande le sien. La direction a choisi **Keycloak**
comme fournisseur d'identité. Votre mission : une seule porte d'entrée, solide là où le risque est fort, et que l'on sait
**refermer**.

📄 Le contexte est dans [`docs/organisation-alcyon.md`](docs/organisation-alcyon.md) : lisez la **section 8** (2 min).

---

## Démarrer

1. Sur la page GitHub du dépôt modèle : **Use this template → Create a new repository**. Choisissez votre compte
   personnel, nommez-le `atelier-s3-sso` et cochez **Private**. Dans *Settings → Collaborators*, ajoutez le formateur.
2. Dans votre dépôt : **Code → Codespaces → Create codespace on main**. La première ouverture prend quelques minutes.
3. Dans le terminal, tapez :

   ```bash
   make liens
   ```

4. Ouvrez les deux adresses affichées (Ctrl + clic), **la console d'abord, le portail ensuite**. GitHub vous demande parfois
   de confirmer l'ouverture : acceptez. Gardez les deux onglets ouverts.

| Adresse | À quoi elle sert | Compte |
|---|---|---|
| **Console Keycloak** | Vous y réglez tout | `admin` / `alcyon-demo` |
| **Portail Paiements** | L'application à protéger | ceux d'Alcyon, mot de passe `Demo-2027!` |

> **Une page ne s'affiche plus ?** Le Codespace s'est mis en veille. Tapez `make demarrer`, attendez une minute, rechargez.
>
> **La console affiche « Something went wrong » ?** Tapez `make demarrer`, puis rechargez la page.
>
> **GitHub vous demande de vous identifier dans une fenêtre privée ?** Les deux adresses sont restées privées. Tapez
> `make public`. Si cela ne suffit pas, faites-le à la main : onglet **PORTS** à côté du terminal, clic droit sur le port
> **8080**, **Port Visibility → Public**, puis la même chose pour le port **5000**.
>
> **Ces adresses sont publiques** pendant l'atelier : toute personne qui les connaît peut les ouvrir, et le mot de passe de la
> console est écrit ici. Ne les partagez pas, n'y mettez aucune donnée réelle, et arrêtez votre Codespace à la fin de la séance.
>
> **Pas de Codespace ?** Le dépôt fonctionne en local avec VS Code, l'extension *Dev Containers* et Docker.

## Comment ça marche

- Aucun code à écrire. Vous travaillez dans la **console Keycloak** et dans quelques fichiers de réponses, dans `travail/`.
- La console est **en anglais** : les noms de menus et de boutons de cet énoncé sont ceux que vous verrez.
- `make check` lit votre configuration et vous dit quoi corriger. Il ne modifie jamais rien.
- **Bloqué ?** `make rattrapage EX=3` configure à votre place les exercices 1 à 3 que vous n'avez pas réussis.
- **Tout est cassé ?** `make zero` efface votre Keycloak et repart de l'état initial. Vos fichiers `travail/` sont conservés.
- Après un `make rattrapage`, les pages de connexion passent en français. C'est voulu, et sans effet sur la suite.
- Enregistrez régulièrement : `git add . && git commit -m "Exercice 3" && git push`

> ⚠️ Aucune donnée réelle de votre entreprise ici : ni nom, ni compte, ni mot de passe, ni adresse de serveur.

> 🏎️ **Vous administrez déjà Keycloak ou Ping AM ?** Prenez la voie rapide : `make rattrapage EX=3`, reconnectez-vous au portail,
> lisez les questions de l'exercice 3, puis commencez à l'exercice 4. Gardez l'exercice 7, c'est le livrable. Le temps gagné va
> aux [parcours experts](#-pour-aller-plus-loin--trois-parcours-experts).

## Les exercices

| # | Exercice | Durée | Guidage |
|---|---|---|---|
| 1 | Raccorder Keycloak à l'annuaire | 25 min | ●●● |
| 2 | Brancher le portail en OpenID Connect | 20 min | ●●● |
| 3 | Lire le jeton et y mettre les droits | 25 min | ●●○ |
| 4 | Exiger un second facteur pour payer | 25 min | ●●○ |
| 5 | Couper un accès, vraiment | 15 min | ●○○ |
| 6 | Fédérer un partenaire | 20 min | ●○○ |
| 7 | Le schéma d'authentification cible → **livrable** | 20 min | ○○○ |
| + | Parcours experts : step-up, passkeys, comparaison avec Ping AM | libre | ○○○ |

Les personnes que vous allez croiser, toutes avec le mot de passe `Demo-2027!` :

| Compte | Qui | Peut valider un virement ? |
|---|---|---|
| `pgarnier` | Paul Garnier, comptabilité fournisseurs | non |
| `ilefort` | Inès Lefort, trésorière | oui |
| `kbenali` | acheteur au siège | à vous de le découvrir |
| `ncherif` | Nadia Cherif, administratrice des serveurs | non |

---

### Exercice 1 : raccorder Keycloak à l'annuaire
**Où travailler :** tout se règle dans la console Keycloak.

Keycloak ne crée pas de nouveaux comptes : il **interroge l'annuaire** de la séance 2. Un départ traité dans l'annuaire vaut
donc aussi pour Keycloak.

**1. Créer le realm.** Un *realm* est un espace étanche : ses utilisateurs, ses applications, ses règles.
**Manage realms → Create realm**, puis *Realm name* : `alcyon` → **Create**.
Vérifiez que `alcyon` est affiché en haut à gauche. Il doit y rester pendant tout l'atelier.

**2. Raccorder l'annuaire.** **User federation → Add Ldap provider**. Remplissez ces champs, laissez tous les autres :

| Champ | Valeur |
|---|---|
| Vendor | `Other` |
| Connection URL | `ldap://localhost:1389` puis **Test connection** |
| Bind DN | `uid=svc-keycloak,ou=Services,dc=alcyon,dc=example` |
| Bind credentials | `lecture-demo` puis **Test authentication** |
| Edit mode | `READ_ONLY` |
| Users DN | `ou=Personnes,dc=alcyon,dc=example` |

![Les champs Edit mode et Users DN](docs/images/ex1-annuaire.png)

**Save**, puis rouvrez `ldap` et choisissez en haut à droite **Action → Sync all users** : 22 comptes arrivent.

**3. Corriger le prénom.** Dans `ldap`, onglet **Mappers**, ouvrez `first name`. *LDAP Attribute* vaut `cn`, qui contient chez
Alcyon le nom complet. Remplacez-le par `givenName` → **Save**. Relancez **Sync all users**.

**4. Importer les groupes.** Onglet **Mappers → Add mapper** :

| Champ | Valeur |
|---|---|
| Name | `groupes` |
| Mapper type | `group-ldap-mapper` |
| LDAP Groups DN | `ou=Groupes,dc=alcyon,dc=example` |
| Mode | `READ_ONLY` |

**Save**, rouvrez `groupes`, puis **Action → Sync LDAP groups to Keycloak** : 16 groupes arrivent dans le menu **Groups**.

```bash
make check EX=1
```

<details><summary>💡 Indices</summary>

- **Test connection** échoue : l'annuaire dort. Tapez `make demarrer`.
- **Test authentication** échoue : relisez le Bind DN. Il commence par `uid=`, pas par `cn=`.
- Le menu **Users** paraît vide : c'est normal avec un annuaire. Tapez un nom, ou `*`, dans la recherche.
- Pourquoi `svc-keycloak` et pas `cn=admin` ? Keycloak a seulement besoin de lire. Le compte administrateur pourrait tout effacer.
- Pourquoi `ou=Personnes` et pas toute la racine ? Plus haut dans l'arbre, vous importeriez aussi les comptes de service et les comptes désactivés.
- Vous avez travaillé dans le realm `master` par erreur ? Recommencez dans `alcyon`, ou tapez `make rattrapage EX=1`.
</details>

### Exercice 2 : brancher le portail en OpenID Connect
**Où travailler :** à deux endroits. Vous déclarez d'abord le portail dans la **console Keycloak**, realm `alcyon` (étape 1). Vous copiez ensuite le
secret qu'elle vous donne dans le fichier **`.env`**, dans VS Code (étape 2).

Le portail ne demandera jamais de mot de passe. Il envoie la personne chez Keycloak, qui la renvoie avec un **code** à usage
unique. Le portail échange ce code, de serveur à serveur, contre des **jetons**.

**1. Déclarer l'application.** **Clients → Create client**, en trois écrans :

| Écran | Champ | Valeur |
|---|---|---|
| General settings | Client ID | `portail-paiements` |
| Capability config | Client authentication | **On** |
| | Authentication flow | **Standard flow** seulement |
| | Require PKCE | **On**, méthode `S256` |
| Login settings | Valid redirect URIs | l'**adresse de retour** affichée par `make liens` |
| | Valid post logout redirect URIs | l'adresse du portail, avec une barre `/` à la fin |

![L'écran Capability config](docs/images/ex2-client.png)

Exemple, si `make liens` affiche `https://mon-codespace-5000.app.github.dev` pour le portail :

```
Valid redirect URIs               https://mon-codespace-5000.app.github.dev/retour
Valid post logout redirect URIs   https://mon-codespace-5000.app.github.dev/
```

**2. Donner le secret au portail.** Onglet **Credentials**, copiez **Client Secret**. Dans VS Code, ouvrez le fichier `.env` :
il est dans la liste de gauche, au même niveau que `README.md`. Collez le secret juste après `CLIENT_SECRET=`, sans espace ni
guillemets. Inutile de redémarrer.

```
CLIENT_SECRET=aB3dE5fG7hJ9kL1mN3pQ5rS7tU9vW1xY     ← exemple, le vôtre est différent
```

**3. Essayer.** Sur le portail, connectez-vous avec `pgarnier`, mot de passe `Demo-2027!`. La page affiche « Bonjour Paul Garnier ».

**4. Comprendre ce qui vient de se passer (3 min).** Rien à saisir ici : vous vérifiez que le portail n'a jamais eu le mot de
passe de Paul. Cliquez sur **Coulisses**, en haut à droite du portail. La page montre votre propre connexion, en cinq étapes :

| Étape de la page | Ce que vous y voyez | Ce qu'il faut en conclure |
|---|---|---|
| 2 | « Le portail ne voit rien de cette étape » | Paul a tapé son mot de passe chez Keycloak, pas sur le portail |
| 3 | `code=...` dans l'adresse de retour | Le navigateur n'apporte qu'un ticket, valable une seule fois |
| 4 | Le portail donne ce code et son secret, et reçoit des jetons | Un code volé ne suffit pas : il faut aussi le secret copié dans `.env` |
| 5 | Le contenu des jetons | Le portail sait enfin qui est là, grâce à Keycloak |

Si vous savez expliquer pourquoi un voleur ne peut rien faire du code seul, l'exercice est réussi.

```bash
make check EX=2
```

<details><summary>💡 Indices</summary>

- `Invalid parameter: redirect_uri` : l'adresse n'est pas exactement la même. Une barre `/` en trop suffit. Copiez-la depuis `make liens`.
- « Keycloak refuse d'échanger le code » : recopiez **Client Secret** dans `.env` et vérifiez que le fichier est enregistré.
- Vous êtes connecté sans rien taper : c'est le SSO. Votre session est déjà ouverte chez Keycloak.
- Le portail affiche une page d'erreur `502` ou reste blanc : tapez `make demarrer`.
- Pourquoi jamais d'étoile (`*`) dans l'adresse de retour ? Un attaquant pourrait se faire envoyer le code.
- **PKCE** : le portail garde un secret à usage unique et le prouve lors de l'échange. Un code volé en route ne sert à rien.
</details>

### Exercice 3 : lire le jeton et y mettre les droits
**Où travailler :** vous tapez les commandes dans le terminal et notez vos réponses dans `travail/ex3_jeton.yaml`. L'étape 3 se fait
dans la console Keycloak.

**1. Lire (10 min).** Restez connecté avec `pgarnier` et tapez :

```bash
make jeton
```

La commande affiche deux jetons : l'**ID token**, puis l'**access token**. Chacun a trois parties : un en-tête, un contenu et une
signature. Le contenu est une liste de champs, avec le nom à gauche, la valeur au milieu et une explication en gris à droite :

```
2. Contenu
     iss                  "https://...-8080.app.github.dev/realms/alcyon"   ← émetteur
     preferred_username   "pgarnier"                                        ← identifiant de connexion
```

| Nom du champ | Vient de l'anglais | Répond à la question |
|---|---|---|
| `iss` | *issuer* | Qui a fabriqué ce jeton ? |
| `sub` | *subject* | De qui parle-t-il ? |
| `aud` | *audience* | Pour quelle application est-il fait ? |
| `iat` | *issued at* | Quand a-t-il été émis ? |
| `exp` | *expiration* | Quand expire-t-il ? |

Répondez aux questions 1 à 4. Les noms sont dans le tableau ; les valeurs sont dans **votre** jeton.

**2. Tricher (3 min).** Et si Paul s'ajoutait lui-même le droit de payer ?

```bash
make falsifier
```

La commande présente trois jetons au portail : le vrai, un jeton modifié, puis un jeton qui se dit non signé. Le portail répond
`200` s'il accepte et `401` s'il refuse. Répondez à la question 5 : elle porte seulement sur le **jeton n° 2**, le jeton modifié.

**3. Mettre les droits dans le jeton (7 min).** Pour l'instant, le portail sait **qui** est là, pas **ce qu'il peut faire**.

> **Retournez dans la console et vérifiez d'abord le realm**, en haut du menu de gauche : à côté de *Current realm*, vous devez
> lire `alcyon`. Si vous lisez `Keycloak`, vous êtes dans le realm d'administration (`master`) et `portail-paiements` n'est
> pas dans la liste des clients. Cliquez sur **Manage realms**, puis sur `alcyon`.

**Clients → portail-paiements → onglet Client scopes → portail-paiements-dedicated → Configure a new mapper →
Group Membership** :

| Champ | Valeur |
|---|---|
| Name | `groupes` |
| Token Claim Name | `groups` |
| Full group path | **Off** |

![Le mapper de groupes](docs/images/ex3-groupes.png)

**Save**. Déconnectez-vous du portail, puis connectez-vous avec `ilefort`, qui est trésorière. Recommencez avec `kbenali`, qui est
**acheteur**. **Rien à écrire ici**, c'est une observation : pour chacun, la page affiche-t-elle les boutons **Valider** à côté
des virements ? Est-ce normal, vu son métier ? Faites-vous une idée, puis comparez :

<details><summary>🔎 Ce qu'il fallait observer</summary>

| Compte | Boutons **Valider** | Ce qu'il faut en conclure |
|---|---|---|
| `ilefort`, trésorière | Oui | C'est normal. Son groupe `GRP-SAP-PAIEMENTS` est maintenant dans le jeton, et le portail le lit |
| `kbenali`, acheteur | Oui | Ce n'est **pas** normal : la même personne peut commander et payer |

Le portail et Keycloak font bien leur travail. Le mauvais droit vient de l'annuaire, et le SSO le transmet tel quel. Nous le
corrigerons en séance 4.
</details>

![Le portail vu par Inès Lefort](docs/images/portail.png)

**4. Comparer avec SAML (5 min).** Ouvrez [`docs/assertion-saml.xml`](docs/assertion-saml.xml) et répondez à la question 6.
Ce sont les mêmes informations, dans une autre langue.

```bash
make check EX=3
```

<details><summary>💡 Indices</summary>

- Question 1 : on demande le **nom** du champ. Question 2 : on demande sa **valeur**.
- Question 3 : `iat` et `exp` sont des nombres de secondes depuis 1970. Exemple : `exp` = 1000 et `iat` = 400 donnent (1000 - 400) / 60 = **10 minutes**.
- `make falsifier` répond « Ce jeton a expiré » : rechargez la page du portail, puis recommencez.
- Question 2 : `make jeton` affiche deux jetons. L'**ID token** dit au portail qui est là. L'**access token** sert à demander une action.
- Question 6 : écrivez le nom de la balise sans `saml:`. Pour `sub`, la balise est `NameID`.
- Les groupes n'apparaissent pas : un jeton déjà émis ne change plus. Déconnectez-vous, puis reconnectez-vous.
- Les groupes commencent par `/` : *Full group path* est resté sur On.
- `kbenali` peut acheter **et** payer. Le SSO n'y est pour rien : il transmet fidèlement un mauvais droit de l'annuaire. Nous le corrigerons en séance 4.
</details>

### Exercice 4 : exiger un second facteur pour payer
**Où travailler :** tout se règle dans la console Keycloak, realm `alcyon`, puis vous essayez sur le portail.

Celles et ceux qui valident les virements doivent présenter un code à 6 chiffres. Les autres gardent leur mot de passe seul.
La règle s'écrit donc ainsi : **si** la personne a le rôle `mfa-obligatoire`, **alors** demander le code.

**1. Créer le rôle, puis le donner au groupe.** Ce sont **deux** réglages, dans deux menus différents. Un rôle que personne n'a
reçu ne sert à rien : sans le second réglage, le code ne sera jamais demandé.

- **Créer le rôle.** Menu **Realm roles → Create role**, *Role name* : `mfa-obligatoire` → **Save**.
- **Donner le rôle au groupe de ceux qui paient.**
  1. Menu **Groups**, cliquez sur `GRP-SAP-PAIEMENTS`, puis sur l'onglet **Role mapping**.
  2. Bouton **Assign role → Realm roles**.
  3. Cochez `mfa-obligatoire`, puis **Assign**.

Vérifiez avant de continuer : `mfa-obligatoire` doit apparaître dans l'onglet **Role mapping** du groupe, comme ici :

![Le rôle mfa-obligatoire donné au groupe GRP-SAP-PAIEMENTS](docs/images/ex4-role-groupe.png)

**2. Copier le parcours de connexion.** On ne touche jamais à l'original.
**Authentication**, ligne `browser`, menu **⋮ → Duplicate**, nom : `browser-mfa-paiements`.

**3. Écrire la règle.** Descendez jusqu'au sous-flux **browser-mfa-paiements Browser - Conditional 2FA** et amenez-le à l'état
de cette image :

![Le sous-flux Conditional 2FA terminé](docs/images/ex4-flux.png)

| Ligne du sous-flux | Réglage |
|---|---|
| *Conditional 2FA* : bouton **+ → Add condition → Condition - user role → Add** | la ligne apparaît en bas |
| Condition - user role | **Required** |
| Condition - user role, roue dentée **⚙** | *Alias* : `role-mfa`. *User role* : cliquez sur **Select Role**, choisissez **Realm roles** (pas *Client roles*), cochez `mfa-obligatoire`, validez. Puis **Save** |
| Condition - user configured | **Disabled** |
| OTP Form | **Required** |

**4. Activer la copie.** En haut à droite : **Action → Bind flow → Browser flow → Save**. Tant que ce n'est pas fait, rien ne change.

**5. Essayer.** Tapez d'abord `make check EX=4`. À ce stade, une seule ligne doit rester : « Vos réglages sont bons, mais personne
n'a encore enregistré de code ». Toute autre ligne vous dit quel réglage corriger.

Déconnectez-vous ensuite du portail et entrez avec `ilefort`. Keycloak vous demande d'enregistrer un code :
- **avec votre téléphone** : FreeOTP, Google Authenticator ou Microsoft Authenticator, puis scannez l'image ;
- **sans téléphone** : cliquez sur **Unable to scan?** (« Impossible de scanner ? »), copiez la clé et tapez-la entre guillemets :

  ```bash
  make code CLE="JBSW Y3DP EHPK 3PXP"
  ```

Déconnectez-vous et recommencez avec `ilefort` : le code est maintenant demandé (`make code` suffit). Puis essayez `pgarnier` :
rien n'a changé pour lui.

```bash
make check EX=4
```

<details><summary>💡 Indices</summary>

- Il y a **deux** lignes « Condition - user configured » dans la page. La bonne est sous **Conditional 2FA**, tout en bas. L'autre dépend de « Organization » : n'y touchez pas.
- Pourquoi désactiver « user configured » ? Elle signifie « demander le code à ceux qui en ont déjà un ». Quelqu'un qui n'en a jamais enregistré passerait sans.
- Pourquoi Required et pas Alternative sur OTP Form ? « Alternative » veut dire « ceci ou autre chose ».
- **Aucun code n'est demandé à `ilefort` ?** Tapez `make check EX=4`. Il y a trois causes possibles :
  - le groupe n'a pas reçu le rôle (étape 1) ;
  - la condition ne contient pas le rôle : rouvrez la roue dentée de *Condition - user role*, `mfa-obligatoire` doit être affiché, puis **Save** (étape 3) ;
  - on ne vous a pas non plus demandé le mot de passe : votre ancienne session est encore ouverte. Essayez dans une **fenêtre privée**.
- Le code est refusé : il change toutes les 30 secondes. Attendez le suivant et retapez-le.
- Vous n'êtes plus sûr de votre flux ? Supprimez le lien avec **Bind flow** sur `browser`, effacez la copie et recommencez. C'est tout l'intérêt de travailler sur une copie.
</details>

### Exercice 5 : couper un accès, vraiment
**Où travailler :** les réglages se font dans la console Keycloak, realm `alcyon`. Vous notez ce que vous observez dans `travail/ex5_sessions.yaml`.

En séance 2, le départ verrouillait le compte et retirait les droits. Est-ce que la personne est vraiment dehors ?

**1. Régler les durées.** **Realm settings** :

| Onglet | Champ | Valeur |
|---|---|---|
| Tokens | Access Token Lifespan | `2` Minutes |
| Sessions | SSO Session Idle | `30` Minutes |
| Sessions | SSO Session Max | `8` Hours |

Un **Save** par onglet.

**2. Observer un départ.**
1. Connectez-vous au portail avec `pgarnier` et **laissez la page ouverte**.
2. Dans le terminal : `make depart`. Paul est verrouillé et perd ses groupes, comme en séance 2.
3. Rechargez la page de Paul. Attendez deux minutes, rechargez encore.
4. Ouvrez une **fenêtre privée**, collez-y l'adresse du portail (`make liens`) et essayez de vous connecter avec `pgarnier`.
   Si GitHub vous demande de vous identifier, tapez `make public`.

Répondez aux questions 1 à 3 dans `travail/ex5_sessions.yaml`.

**3. Révoquer.** **Users**, cherchez `pgarnier`, onglet **Sessions → Logout all sessions → Confirm**. Rechargez la page de Paul
toutes les 30 secondes. Notez au bout de combien de temps il est
déconnecté, puis répondez aux questions 4 et 5 dans le même fichier.

```bash
make check EX=5
```

<details><summary>💡 Indices</summary>

- Trois durées à ne pas confondre. Le **jeton d'accès** se renouvelle tout seul. La session **Idle** s'arrête si la personne ne fait rien. La session **Max** s'arrête quoi qu'il arrive.
- Question 3 : imaginez Paul qui recharge la page toutes les 5 minutes. Quel réglage finit par l'arrêter ?
- Pourquoi ne pas mettre le jeton à 5 secondes ? Chaque renouvellement interroge Keycloak. Multipliez par 9 000 collaborateurs.
- Vous avez manqué l'observation ? `make retour` fait revenir Paul : reconnectez-le, puis relancez `make depart`.
</details>

### Exercice 6 : fédérer un partenaire
**Où travailler :** les réglages se font dans la console Keycloak, realm `alcyon`. Vous notez vos réponses dans `travail/ex6_federation.yaml`.

Les 400 salariés du transporteur **Logivia** ont déjà un compte chez leur employeur. Plutôt que d'en créer 400 de plus,
Alcyon va **faire confiance** au fournisseur d'identité de Logivia. Il est déjà en service, dans un autre realm.

**1. Préparer leur place.** **Groups → Create group** : `PARTENAIRE-LOGIVIA`.

**2. Établir la confiance.** **Identity providers → OpenID Connect v1.0** :

| Champ | Valeur |
|---|---|
| Alias | `logivia` |
| Display name | `Logivia (partenaire)` |
| Discovery endpoint | `http://localhost:8080/realms/logivia/.well-known/openid-configuration` |
| Client ID | `courtage-alcyon` |
| Client Secret | `logivia-demo-secret` |

**Add**. Dans la page qui s'ouvre, retrouvez deux réglages et **laissez-les tels quels** : *Validate Signatures* sur On,
*Trust Email* sur Off.

**3. Limiter la confiance.** Onglet **Mappers → Add mapper** :

![Le mapper qui range les arrivants dans un groupe](docs/images/ex6-mapper.png)

Pour choisir le groupe : **Select group**, cherchez `PARTENAIRE`, ouvrez-le, puis **Select**.

**4. Essayer.** Déconnectez-vous du portail, puis cliquez sur **Logivia (partenaire)** sous le formulaire de connexion.

| Compte | Mot de passe | Ce qu'il faut observer |
|---|---|---|
| `nferrand` | `Logivia-2027!` | L'adresse de la page où vous tapez le mot de passe, puis les groupes reçus |
| `intrus` | `Logivia-2027!` | Son adresse e-mail est celle de la directrice financière d'Alcyon. Entre-t-il directement dans son compte, ou Keycloak demande-t-il quelque chose ? |

Répondez ensuite aux quatre questions de `travail/ex6_federation.yaml`.

```bash
make check EX=6
```

<details><summary>💡 Indices</summary>

- Pour changer de compte, utilisez une **fenêtre privée** : votre session Logivia reste ouverte, elle aussi. C'est du SSO.
- `Invalid redirect_uri` chez Logivia : l'alias n'est pas exactement `logivia`. Il fait partie de l'adresse de retour.
- Avec `intrus`, allez jusqu'au bout : cliquez sur **Add to existing account** et lisez ce que Keycloak demande.
- Nora n'a pas son groupe : elle est venue avant le mapper. Avec *Sync mode override* sur **Force**, il suffit de la reconnecter.
- Même principe avec un magasin rattaché à **deux organisations** : deux fournisseurs d'identité, un seul point d'entrée qui décide des droits.
</details>

### Exercice 7 : le schéma d'authentification cible
**Où travailler :** dans le fichier `travail/ex7_schema.yaml`, sans la console. À lire d'abord : [`docs/populations.md`](docs/populations.md) (4 min)

Plus de clics. Alcyon a six populations très différentes, du siège à la caisse, et un assistant d'IA. Pour chacune : quel
facteur, quel protocole, qui gère l'identité, combien de temps dure la session. Et surtout **pourquoi**. Il n'y a pas une
seule bonne réponse. Terminez par la politique de mots de passe, puis :

```bash
make check EX=7
make schema
```

`make schema` crée un **nouveau fichier**, `livrables/schema-authentification.md` : c'est votre livrable fil rouge n° 3.

**Voir le schéma.** Dans la liste des fichiers à gauche, ouvrez le dossier `livrables` et cliquez sur `schema-authentification.md`.
Si vous voyez du texte brut au lieu du dessin, cliquez sur le bouton **Ouvrir en mode aperçu** (*Open Preview* si VS Code est en
anglais), en haut à droite du fichier. Poussez ensuite ce fichier sur GitHub, qui affiche aussi le dessin.

<details><summary>💡 Indices</summary>

- Partez de la colonne « Ce qui inquiète la sécurité », puis vérifiez que le métier peut encore travailler.
- `session_heures` est un nombre : `0.5` = 30 minutes, avec un **point**, pas une virgule.
- Caisse : un téléphone personnel est exclu, et 15 caractères à chaque prise de poste aussi. Que reste-t-il ?
- Assistant d'IA : personne ne tapera de code. Que peut présenter un programme ?
- Pas de dossier ou de fichier `schema-authentification.md` ? `make schema` ne le crée que si l'exercice 7 est réussi : lisez ce qu'affiche la commande.
- Aucun aperçu pour `travail/ex7_schema.yaml` : c'est normal, ce fichier contient vos réponses, pas le schéma.
</details>

---

## ➕ Pour aller plus loin : trois parcours experts

Choisissez-en un. Terminez d'abord les exercices 1 à 4 (`make rattrapage EX=4` si besoin).

### Parcours A : demander plus, seulement quand c'est nécessaire (*step-up*)

Une session ouverte le matin suffit pour consulter. Au-delà de **100 000 €**, le portail exige un second facteur **au moment
de valider**. Il le demande avec le paramètre `acr_values`, et lit la réponse dans le champ `acr` du jeton.

1. Dans `.env`, mettez `STEP_UP=oui`.
2. **Realm settings → General → ACR to LoA Mapping** : `simple` → `1`, `renforce` → `2`.
3. Construisez un flux `browser-renforce` avec deux sous-flux conditionnels, chacun commençant par
   **Condition - Level of Authentication** : niveau 1 avec *Username Password Form* ; niveau 2, *Max Age* `0`, avec *OTP Form*.
   Activez-le avec **Bind flow**.
4. Avec `ilefort`, validez V-1042 (9 350 €), puis V-1043 (612 000 €). Après chacun, regardez le champ `acr` dans
   **Coulisses** : il passe de `simple` à `renforce`. C'est la preuve que le code a été redemandé pour le gros virement.

Vous préférez étudier le résultat ? `make rattrapage EX=A` construit le flux. Vérification : `make check EX=A`.

**À discuter à l'oral, rien à écrire :** le portail vérifie-t-il `acr` au retour ? Que se passerait-il s'il se contentait de le demander ?

### Parcours B : se passer de mot de passe (*passkeys*)

1. **Authentication → onglet Policies → Webauthn Passwordless Policy → Enable Passkeys : On → Save**.
2. **Users**, cherchez `ncherif`, champ **Required user actions** : ajoutez `Webauthn Register Passwordless` → **Save**.
3. Sur le portail, connectez-vous avec `ncherif` dans Chrome, Edge ou Safari. Keycloak vous propose d'enregistrer une passkey :
   acceptez avec Windows Hello, Touch ID, votre téléphone ou une clé de sécurité.
4. Déconnectez-vous et revenez : le bouton **Sign in with Passkey** remplace le mot de passe.

Vérification : `make check EX=B`.

**À discuter à l'oral, rien à écrire :** pourquoi un faux site ne peut-il pas utiliser cette passkey ? Que faites-vous si Nadia perd son appareil ?
Une passkey synchronisée entre appareils convient-elle à une administratrice ?

### Parcours C : comparer Ping AM (ForgeRock) et Keycloak

Vous administrez l'un des deux ? Remplissez [`livrables/comparaison-ping-keycloak.md`](livrables/comparaison-ping-keycloak.md).
Comparez les produits, jamais la configuration de votre entreprise. Votre tableau servira au groupe.

**Encore plus loin**, pour vous, sans réponse à rendre :
- Un partenaire utilise Microsoft Entra ID. Quels champs de l'exercice 6 changent, et qui vous donne leurs valeurs ?
- Dans le realm `alcyon`, créez un client `assistant-ia` avec *Service account roles* seulement, puis demandez-lui un jeton en
  `client_credentials`. Quel champ manque par rapport au jeton de Paul ?
- Réglez la politique de mots de passe de l'exercice 7 dans Keycloak : **Authentication → Policies → Password policy**. Pourquoi
  n'a-t-elle aucun effet sur les comptes de l'annuaire en lecture seule ?

---

## Rappels de cours

| Notion | En une phrase |
|---|---|
| **Authentification / autorisation** | Prouver qui l'on est, puis savoir ce que l'on peut faire. |
| **MFA** | Deux preuves de natures différentes : ce que je sais, ce que je possède, ce que je suis. |
| **TOTP** | Un code calculé à partir d'une clé partagée et de l'heure. Il peut être hameçonné. |
| **FIDO2 / passkey** | Une clé privée qui ne quitte pas son coffre et qui est liée à l'adresse du site. Elle résiste à l'hameçonnage. |
| **SSO** | Une seule connexion ouvre plusieurs applications. |
| **OAuth 2.0** | Déléguer un **accès** : « cette application peut faire ceci en mon nom ». |
| **OpenID Connect** | OAuth 2.0 plus l'**identité** : un ID token dit qui est connecté. |
| **SAML 2.0** | Le même besoin, avec une assertion XML signée. Courant dans les progiciels. |
| **JWT** | Un jeton signé, lisible par tous, modifiable par personne. |
| **Fédération** | Faire confiance au fournisseur d'identité d'une autre organisation. |
| **Session / jeton** | La session vit chez le fournisseur d'identité, le jeton chez l'application. Les deux doivent s'arrêter. |

## Pour réviser

- NIST SP 800-63B-4 (2025), [Authentication and Authenticator Management](https://pages.nist.gov/800-63-4/sp800-63b.html)
- ANSSI, *Recommandations relatives à l'authentification multifacteur et aux mots de passe* (2021)
- ANSSI, [Fiches pratiques ReCyF](https://messervices.cyber.gouv.fr/guides/fiches-pratiques-recyf), fiche « Gestion des identités »
- CNIL, [Recommandation sur l'authentification multifacteur](https://www.cnil.fr/fr/recommandation-mfa) (2025)
- IETF, [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700), bonnes pratiques de sécurité pour OAuth 2.0
- [Documentation de Keycloak](https://www.keycloak.org/documentation)
