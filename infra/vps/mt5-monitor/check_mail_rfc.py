#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_mail_rfc.py — vérifie qu'un message produit par digest_mail.py est propre.

Contrôle exactement les défauts mesurés sur les anciens mails :
  - Date: et Message-ID: présents (Gmail triait dans le désordre sans eux) ;
  - sujet correct (décodé, contient « OMNI — Rapport du JJ/MM/AAAA ») ;
  - AUCUNE ligne du message > 998 octets (RFC 5322 : le relais coupait les balises) ;
  - encodage UTF-8 valide une fois décodé ;
  - partie texte ET partie HTML présentes (multipart/alternative).

Usage : check_mail_rfc.py message.eml   (sortie 0 = tout bon, 1 = au moins un défaut)
"""

import re
import sys
from email import policy
from email.parser import BytesParser

LIMIT = 998


def main(path: str) -> int:
    with open(path, "rb") as f:
        raw = f.read()
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    ok = True

    def check(label: str, cond: bool, detail: str = "") -> None:
        nonlocal ok
        if not cond:
            ok = False
        print(f"[{'OK ' if cond else 'FAIL'}] {label}" + (f" — {detail}" if detail else ""))

    check("en-tete Date", bool(msg["Date"]), str(msg["Date"] or ""))
    check("en-tete Message-ID", bool(msg["Message-ID"]), str(msg["Message-ID"] or ""))
    check("en-tete From", bool(msg["From"]), str(msg["From"] or ""))
    check("en-tete To", bool(msg["To"]), str(msg["To"] or ""))
    check("en-tete Reply-To", bool(msg["Reply-To"]), str(msg["Reply-To"] or ""))

    subject = str(msg["Subject"] or "")
    check("sujet au format attendu",
          bool(re.match(r"^OMNI — Rapport du \d{2}/\d{2}/\d{4} — .+ — \d+ trades$", subject)),
          subject)

    # Longueur de ligne sur le message BRUT tel qu'il part sur le fil.
    longest, longest_no = 0, 0
    for i, line in enumerate(raw.split(b"\n"), 1):
        n = len(line.rstrip(b"\r"))
        if n > longest:
            longest, longest_no = n, i
    check(f"aucune ligne > {LIMIT} octets", longest <= LIMIT,
          f"ligne la plus longue = {longest} octets (ligne {longest_no})")

    parts = {p.get_content_type(): p for p in msg.walk() if not p.is_multipart()}
    check("partie texte presente", "text/plain" in parts)
    check("partie HTML presente", "text/html" in parts)
    check("structure multipart/alternative",
          msg.get_content_type() == "multipart/alternative", msg.get_content_type())

    for ctype, part in parts.items():
        payload = part.get_payload(decode=True) or b""
        try:
            text = payload.decode("utf-8")
        except UnicodeDecodeError as e:
            check(f"UTF-8 valide ({ctype})", False, str(e))
            continue
        check(f"UTF-8 valide ({ctype})", True, f"{len(text)} caracteres")
        check(f"contenu non vide ({ctype})", len(text.strip()) > 200,
              f"{len(text.strip())} caracteres utiles")
        cte = str(part["Content-Transfer-Encoding"] or "")
        check(f"encodage de transfert sur ({ctype})", cte.lower() == "quoted-printable", cte)

    # Aucun drawdown impossible ne doit apparaitre.
    whole = raw.decode("utf-8", "replace")
    bad_dd = re.findall(r"[Dd]rawdown[^\n]{0,60}?(\d{3,}(?:[.,]\d+)?)\s*%", whole)
    check("aucun drawdown > 100 %", not bad_dd, ", ".join(bad_dd))

    print("\nRESULTAT :", "TOUT EST PROPRE" if ok else "DEFAUTS DETECTES")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: check_mail_rfc.py message.eml", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
