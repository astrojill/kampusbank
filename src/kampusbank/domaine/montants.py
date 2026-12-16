"""Écriture des montants en français : 1094.1 -> "1 094,10 €".

Cette fonction est écrite une seule fois (EC5) et sert à deux endroits :
- dans les messages des exceptions métier (« Solde insuffisant : 50,00 € ... ») ;
- dans l'interface, à travers le module ihm/presentation.py.
"""

from decimal import Decimal


def formater_montant(montant: Decimal) -> str:
    """1094.1 -> "1 094,10 €" (format français)."""
    texte = f"{montant:,.2f}"  # "1,094.10"
    texte = texte.replace(",", " ").replace(".", ",")  # "1 094,10"
    return f"{texte} €"
