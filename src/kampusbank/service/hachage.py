"""Hachage des mots de passe avec bcrypt (RG1)."""

import bcrypt


class HacheurMotDePasse:
    """Hache et vérifie les mots de passe avec bcrypt.

    Un hachage est à sens unique : on ne peut pas retrouver le mot de passe à
    partir du hachage. Pour vérifier une connexion, on re-hache le mot de passe
    saisi et on compare (c'est ce que fait ``bcrypt.checkpw``).

    bcrypt ajoute un "sel" aléatoire : hacher deux fois le même mot de passe
    donne deux résultats différents, ce qui protège contre les tables de
    hachages précalculés.

    Le coût (nombre de tours) vient de la configuration. Les tests utilisent un
    coût faible pour aller plus vite. Ce hacheur est donné aux services par leur
    constructeur (injection de dépendances).
    """

    def __init__(self, cout: int = 12) -> None:
        self._cout = cout

    def hacher(self, mot_de_passe: str) -> str:
        """Renvoie le hachage bcrypt du mot de passe, sous forme de texte."""
        sel = bcrypt.gensalt(rounds=self._cout)
        hachage = bcrypt.hashpw(mot_de_passe.encode("utf-8"), sel)
        return hachage.decode("utf-8")

    def verifier(self, mot_de_passe: str, mot_de_passe_hash: str) -> bool:
        """Renvoie True si le mot de passe correspond au hachage enregistré."""
        try:
            return bcrypt.checkpw(mot_de_passe.encode("utf-8"), mot_de_passe_hash.encode("utf-8"))
        except ValueError:
            # Hachage enregistré illisible, ou mot de passe saisi trop long :
            # dans les deux cas, la connexion est refusée.
            return False
