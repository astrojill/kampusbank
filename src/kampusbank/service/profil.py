"""Service de profil : le client consulte et modifie ses informations personnelles."""

from datetime import date

from kampusbank.domaine.exceptions import AuthentificationError, UtilisateurIntrouvableError
from kampusbank.domaine.utilisateur import User
from kampusbank.domaine.validation import valider_mot_de_passe
from kampusbank.persistance.depot import Depot
from kampusbank.service.controles import verifier_email_disponible
from kampusbank.service.hachage import HacheurMotDePasse
from kampusbank.service.session import Session


class ServiceProfil:
    """Consultation et modification du profil de l'utilisateur connecté.

    RG2 : chaque méthode commence par ``exiger_connexion()``.
    EC5 : les contrôles (email, téléphone, mot de passe) sont les MÊMES que
    pour l'inscription : on réutilise le module de validation et
    ``verifier_email_disponible``.
    """

    def __init__(self, depot: Depot, hacheur: HacheurMotDePasse, session: Session) -> None:
        self._depot = depot
        self._hacheur = hacheur
        self._session = session

    def consulter_profil(self) -> User:
        """Renvoie les informations à jour de l'utilisateur connecté."""
        connecte = self._session.exiger_connexion()
        return self._charger(connecte.id)

    def modifier_profil(
        self,
        nom: str,
        prenom: str,
        email: str,
        telephone: str,
        adresse: str,
        date_naissance: date,
    ) -> User:
        """Modifie les informations personnelles de l'utilisateur connecté.

        On travaille sur une copie lue dans le dépôt : si une valeur est
        invalide, une exception est levée AVANT l'enregistrement, et rien
        n'est modifié.
        """
        connecte = self._session.exiger_connexion()
        utilisateur = self._charger(connecte.id)

        utilisateur.email = verifier_email_disponible(self._depot, email, sauf_id=utilisateur.id)
        utilisateur.nom = nom
        utilisateur.prenom = prenom
        utilisateur.telephone = telephone
        utilisateur.adresse = adresse
        utilisateur.date_naissance = date_naissance

        self._depot.enregistrer_utilisateur(utilisateur)
        self._session.ouvrir(utilisateur)  # la session garde la version à jour
        return utilisateur

    def changer_mot_de_passe(self, ancien_mot_de_passe: str, nouveau_mot_de_passe: str) -> None:
        """Change le mot de passe, après vérification de l'ancien (RG1, RG16)."""
        connecte = self._session.exiger_connexion()
        utilisateur = self._charger(connecte.id)

        if not self._hacheur.verifier(ancien_mot_de_passe, utilisateur.mot_de_passe_hash):
            raise AuthentificationError("L'ancien mot de passe est incorrect.")
        valider_mot_de_passe(nouveau_mot_de_passe)

        utilisateur.changer_mot_de_passe_hash(self._hacheur.hacher(nouveau_mot_de_passe))
        self._depot.enregistrer_utilisateur(utilisateur)
        self._session.ouvrir(utilisateur)

    def _charger(self, id_utilisateur: int) -> User:
        """Relit l'utilisateur dans le dépôt (il a pu être supprimé entre-temps)."""
        utilisateur = self._depot.trouver_utilisateur(id_utilisateur)
        if utilisateur is None:
            raise UtilisateurIntrouvableError("Utilisateur introuvable.")
        return utilisateur
