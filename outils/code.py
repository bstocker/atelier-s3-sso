#!/usr/bin/env python3
"""Remplace l'application du téléphone : calcule le code à 6 chiffres à partir de la clé affichée par Keycloak.

    make code CLE="JBSW Y3DP ..."    la première fois
    make code                        les fois suivantes
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import struct
import sys
import time

from contexte import ETAT


def totp(cle: bytes, instant: float) -> str:
    """RFC 6238 : un code dépend de la clé partagée et de l'heure, par tranches de 30 secondes."""
    h = hmac.new(cle, struct.pack(">Q", int(instant // 30)), hashlib.sha1).digest()
    p = h[-1] & 15
    return f"{(struct.unpack('>I', h[p:p + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"


def main() -> int:
    f = ETAT / "cle-totp"
    texte = "".join(sys.argv[1:]).replace(" ", "").upper()
    if not texte and f.exists():
        texte = f.read_text()
    if not texte:
        print('Indiquez la clé affichée par Keycloak, entre guillemets : make code CLE="JBSW Y3DP ..."')
        return 1
    try:
        cle = base64.b32decode(texte + "=" * (-len(texte) % 8))
    except ValueError:
        print("Cette clé n'est pas valable : elle ne contient que des lettres et les chiffres 2 à 7. Recopiez-la entière.")
        return 1
    f.write_text(texte)
    reste = 30 - int(time.time()) % 30
    print(f"Code : {totp(cle, time.time())}   (encore {reste} s" + (", attendez le suivant si vous êtes juste)" if reste < 8 else ")"))
    print("Dans la vraie vie, cette clé reste dans le téléphone : la garder à côté du mot de passe annule le second facteur.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
