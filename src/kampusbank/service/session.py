"""Session : qui est connecté en ce moment (RG2)."""

from kampusbank.domaine.exceptions import AccesRefuseError
from kampusbank.domaine.utilisateur import User


class Session:
    """Retient l'utilisateur connecté.

    Un seul utilisateur est connecté à la fois dans l'application. Tous les
    services reçoivent la MÊME session (injection par le constructeur) : quand
    le service d'authentification ouvre la session, les autres services voient
    tout de suite qui est connecté.

    RG2 : les services appellent ``exiger_connexion()`` (fonctions client) ou
    ``exiger_admin()`` (fonctions d'administration) au début de chaque action.
    """

    def __init__(self) -> None:
        self._utilisateur: User | None = None

    @property
    def utilisateur(self) -> User | None:
        """L'utilisateur connecté, ou None si personne n'est connecté."""
        return self._utilisateur

    def est_connecte(self) -> bool:
        """Renvoie True si un utilisateur est connecté."""
        return self._utilisateur is not None

    def ouvrir(self, utilisateur: User) -> None:
        """Connecte l'utilisateur (remplace l'éventuel utilisateur précédent)."""
        self._utilisateur = utilisateur

    def fermer(self) -> None:
        """Déconnecte l'utilisateur."""
        self._utilisateur = None

    def exiger_connexion(self) -> User:
        """RG2 : renvoie l'utilisateur connecté, ou lève AccesRefuseError."""
        if self._utilisateur is None:
            raise AccesRefuseError("Vous devez être connecté pour effectuer cette action.")
        return self._utilisateur

    def exiger_admin(self) -> User:
        """RG2 : renvoie l'administrateur connecté, ou lève AccesRefuseError."""
        utilisateur = self.exiger_connexion()
        if not utilisateur.admin:
            raise AccesRefuseError("Cette action est réservée aux administrateurs.")
        return utilisateur
