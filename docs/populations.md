# Six populations, six façons de se connecter

> Alcyon est une organisation fictive. Ce document sert à l'exercice 7 (lecture : 4 min).

| Population | Qui, combien | Ce que demande le métier | Ce qui inquiète la sécurité |
|---|---|---|---|
| **Siège** | 9 000 collaborateurs, un PC chacun | Se connecter une fois le matin | Hameçonnage : les messageries sont la première cible |
| **Paiements** | 12 personnes à la trésorerie | Valider 1,2 Md€ de virements par mois, sans blocage un jour d'échéance | Un seul compte volé suffit à payer un faux fournisseur |
| **Administrateurs** | 2 300 comptes, internes et prestataires | Intervenir vite, y compris la nuit | L'incident de décembre est parti de là. Un code à 6 chiffres peut être hameçonné en direct |
| **Caisse** | 34 000 caisses, 5 personnes par jour sur chacune | Prendre la caisse en 3 secondes, avec des mains occupées | Savoir qui a fait la remise ; pas de téléphone personnel en caisse |
| **Logivia** | 400 salariés du transporteur | Utiliser le portail WMS avec leur compte habituel | Alcyon n'apprend jamais les départs de Logivia |
| **Assistant d'IA** | 1 programme, qui lit les commandes la nuit | Fonctionner sans personne devant l'écran | Un secret oublié dans un script, des droits trop larges |

## Repères

**Facteurs.** Le mot de passe et le code TOTP peuvent être hameçonnés : un faux site les relaie en direct au vrai.
Une passkey ou une clé FIDO2 est liée à l'adresse du site : sur un faux site, elle ne répond pas.

**Protocoles.** OpenID Connect pour les applications récentes, web et mobiles. SAML 2.0 reste courant dans les
progiciels. `client_credentials` est le flux OAuth 2.0 prévu pour une application qui agit en son propre nom.

**Sessions.** Une session longue fatigue moins l'utilisateur, mais un voleur de session en profite plus longtemps.
On raccourcit là où le risque est fort.

**Mots de passe, NIST SP 800-63B-4 (2025).**
- au moins **15 caractères** si le mot de passe est le seul facteur, au moins **8** s'il est accompagné d'un second facteur ;
- **pas** de règle de composition (majuscule, chiffre, symbole) ;
- **pas** de changement périodique, mais un changement immédiat si le mot de passe a fuité ;
- comparaison obligatoire à une **liste noire** de mots de passe connus ou volés.

**Et l'ANSSI ?** Même direction : pas d'expiration par défaut pour les comptes non sensibles (R24), contrôle des mots de
passe courants ou compromis (R27), pas de code par SMS (R8). Une différence : l'ANSSI recommande une expiration, de 1 à
3 ans, pour les comptes à privilèges (R25).
