"""Conversion des saisies de l'interface (texte) en valeurs Python.

Les champs d'une fenêtre ne contiennent que du texte. Les dates doivent être
converties avant d'être données aux services. Les autres contrôles (email,
montant...) sont faits par le module de validation du domaine (EC5) : on ne
les refait pas ici.
"""

from datetime import date, datetime

from kampusbank.domaine.exceptions import DonneeInvalideError

FORMAT_DATE = "%d/%m/%Y"


def lire_date(texte: str, nom_champ: str) -> date:
    """Convertit "17/05/2000" en date(2000, 5, 17). Lève DonneeInvalideError sinon."""
    try:
        return datetime.strptime(texte.strip(), FORMAT_DATE).date()
    except ValueError:
        raise DonneeInvalideError(
            f"{nom_champ} : date attendue au format JJ/MM/AAAA (par exemple 17/05/2000)."
        ) from None


def lire_date_facultative(texte: str, nom_champ: str) -> date | None:
    """Comme lire_date, mais un champ vide donne None (pas de filtre)."""
    if texte.strip() == "":
        return None
    return lire_date(texte, nom_champ)
