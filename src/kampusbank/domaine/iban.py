"""Génération et mise en forme des IBAN KampusBank (RG4).

Format : FR76-KPBK-XXXX-XXXX-XXXX-XXXX-XXX, où chaque X est un chiffre
(19 chiffres au total).

L'unicité ne peut pas être garantie ici (il faut connaître les comptes
existants) : c'est le service des comptes qui vérifie qu'un IBAN généré
n'est pas déjà utilisé.
"""

import random

PREFIXE_IBAN = "FR76-KPBK"
NOMBRE_DE_CHIFFRES = 19


def formater_iban(chiffres: str) -> str:
    """Met 19 chiffres au format FR76-KPBK-XXXX-XXXX-XXXX-XXXX-XXX."""
    groupes = [chiffres[0:4], chiffres[4:8], chiffres[8:12], chiffres[12:16], chiffres[16:19]]
    return PREFIXE_IBAN + "-" + "-".join(groupes)


def generer_iban(aleatoire: random.Random) -> str:
    """Génère un IBAN au hasard.

    Le générateur de nombres aléatoires est donné en paramètre : les tests
    peuvent ainsi utiliser un générateur prévisible (avec une "graine" fixe).
    """
    chiffres = "".join(str(aleatoire.randint(0, 9)) for _ in range(NOMBRE_DE_CHIFFRES))
    return formater_iban(chiffres)
