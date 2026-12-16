"""Service d'authentification : inscription, connexion, déconnexion (RG1 à RG3)."""

from datetime import date, datetime, timedelta

from kampusbank.config.configuration import ConfigAdminInitial, ConfigSecurite
from kampusbank.domaine.exceptions import AuthentificationError, UtilisateurBloqueError
from kampusbank.domaine.utilisateur import User
from kampusbank.domaine.validation import valider_mot_de_passe
from kampusbank.persistance.depot import Depot
from kampusbank.service.controles import verifier_email_disponible
from kampusbank.service.hachage import HacheurMotDePasse
from kampusbank.service.horloge import Horloge
from kampusbank.service.session import Session

# Même message pour un email inconnu et un mauvais mot de passe : on ne
# révèle pas à un pirate quels emails sont inscrits.
MESSAGE_ECHEC_CONNEXION = "Email ou mot de passe incorrect."


class ServiceAuthentification:
    """Inscription, connexion et déconnexion des utilisateurs.

    Toutes ses dépendances sont reçues par le constructeur (injection de
    dépendances) : le service ne crée lui-même ni le dépôt, ni le hacheur, ni
    la session. C'est le module d'assemblage qui les fabrique et les lui donne.
    """

    def __init__(
        self,
        depot: Depot,
        hacheur: HacheurMotDePasse,
        session: Session,
        config_securite: ConfigSecurite,
        horloge: Horloge = datetime.now,
    ) -> None:
        self._depot = depot
        self._hacheur = hacheur
        self._session = session
        self._config_securite = config_securite
        self._horloge = horloge

    def inscrire(
        self,
        nom: str,
        prenom: str,
        email: str,
        telephone: str,
        adresse: str,
        date_naissance: date,
        mot_de_passe: str,
    ) -> User:
        """Crée un nouveau compte client et l'enregistre.

        - RG16 : le mot de passe est vérifié ;
        - RG14 : l'email doit être valide et pas encore utilisé ;
        - RG1  : le mot de passe est haché AVANT de créer l'utilisateur, donc
          avant tout enregistrement ;
        - RG15 et les champs obligatoires sont vérifiés par la classe User.
        """
        valider_mot_de_passe(mot_de_passe)
        email_propre = verifier_email_disponible(self._depot, email)
        utilisateur = User(
            id=self._depot.nouvel_id_utilisateur(),
            nom=nom,
            prenom=prenom,
            email=email_propre,
            telephone=telephone,
            adresse=adresse,
            date_naissance=date_naissance,
            mot_de_passe_hash=self._hacheur.hacher(mot_de_passe),
        )
        self._depot.enregistrer_utilisateur(utilisateur)
        return utilisateur

    def connecter(self, email: str, mot_de_passe: str) -> User:
        """Vérifie l'email et le mot de passe, puis ouvre la session.

        RG3 : après ``max_echecs_connexion`` échecs consécutifs (5), l'utilisateur
        est bloqué pendant ``duree_blocage_minutes`` (15). Pendant le blocage,
        même le bon mot de passe est refusé.
        """
        maintenant = self._horloge()
        utilisateur = self._depot.trouver_utilisateur_par_email(email)
        if utilisateur is None:
            raise AuthentificationError(MESSAGE_ECHEC_CONNEXION)

        if utilisateur.est_bloque(maintenant):
            raise UtilisateurBloqueError(self._message_blocage(utilisateur))

        if not self._hacheur.verifier(mot_de_passe, utilisateur.mot_de_passe_hash):
            utilisateur.enregistrer_echec_connexion(
                maintenant,
                self._config_securite.max_echecs_connexion,
                timedelta(minutes=self._config_securite.duree_blocage_minutes),
            )
            self._depot.enregistrer_utilisateur(utilisateur)
            if utilisateur.est_bloque(maintenant):
                raise UtilisateurBloqueError(self._message_blocage(utilisateur))
            raise AuthentificationError(MESSAGE_ECHEC_CONNEXION)

        # Connexion réussie : on oublie les échecs précédents
        utilisateur.reinitialiser_echecs_connexion()
        self._depot.enregistrer_utilisateur(utilisateur)
        self._session.ouvrir(utilisateur)
        return utilisateur

    def deconnecter(self) -> None:
        """Ferme la session."""
        self._session.fermer()

    def initialiser_admin(self, config_admin: ConfigAdminInitial) -> None:
        """Crée l'administrateur initial décrit dans la configuration, s'il n'en existe aucun.

        Appelé au démarrage de l'application. Dès qu'un administrateur existe,
        rien ne se passe : on peut donc l'appeler à chaque lancement.

        On teste "existe-t-il un administrateur ?" et non "l'email de la
        configuration existe-t-il ?" : sinon, un administrateur qui change son
        email dans son profil ferait recréer, au lancement suivant, un second
        administrateur avec le mot de passe par défaut.
        """
        if any(utilisateur.admin for utilisateur in self._depot.lister_utilisateurs()):
            return
        valider_mot_de_passe(config_admin.mot_de_passe)
        admin = User(
            id=self._depot.nouvel_id_utilisateur(),
            nom=config_admin.nom,
            prenom=config_admin.prenom,
            email=verifier_email_disponible(self._depot, config_admin.email),
            telephone=config_admin.telephone,
            adresse=config_admin.adresse,
            date_naissance=config_admin.date_naissance,
            mot_de_passe_hash=self._hacheur.hacher(config_admin.mot_de_passe),
            admin=True,
        )
        self._depot.enregistrer_utilisateur(admin)

    @staticmethod
    def _message_blocage(utilisateur: User) -> str:
        """Message affiché quand l'utilisateur est bloqué (RG3)."""
        fin = utilisateur.bloque_jusqu_a
        heure = f"{fin:%H:%M}" if fin is not None else "plus tard"
        return f"Trop d'échecs de connexion : compte bloqué. Réessayez après {heure}."
