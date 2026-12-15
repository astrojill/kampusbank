"""Contrôleur de l'authentification : connexion, inscription, choix de l'espace."""

from kampusbank.assemblage import Application
from kampusbank.domaine.exceptions import KampusBankError
from kampusbank.domaine.utilisateur import User
from kampusbank.ihm.controleurs.client import ControleurClient
from kampusbank.ihm.fenetre import FenetrePrincipale
from kampusbank.ihm.presentation import FormulaireIdentite
from kampusbank.ihm.saisie import lire_date
from kampusbank.ihm.vues.connexion import VueConnexion, VueInscription


class ControleurAuthentification:
    """Gère les écrans de connexion et d'inscription, puis ouvre le bon espace."""

    def __init__(self, fenetre: FenetrePrincipale, application: Application) -> None:
        self._fenetre = fenetre
        self._application = application
        self._vue_connexion: VueConnexion | None = None
        self._vue_inscription: VueInscription | None = None

    # --- Écrans -----------------------------------------------------------------------

    def afficher_connexion(self, email: str = "") -> None:
        """Affiche l'écran de connexion (éventuellement avec l'email déjà rempli)."""
        self._vue_connexion = VueConnexion(
            self._fenetre,
            on_connexion=self.connecter,
            on_inscription=self.afficher_inscription,
            email_initial=email,
        )
        self._fenetre.afficher(self._vue_connexion)

    def afficher_inscription(self) -> None:
        """Affiche l'écran d'inscription."""
        self._vue_inscription = VueInscription(
            self._fenetre, on_valider=self.inscrire, on_retour=self.afficher_connexion
        )
        self._fenetre.afficher(self._vue_inscription)

    # --- Actions ----------------------------------------------------------------------

    def connecter(self, email: str, mot_de_passe: str) -> None:
        """Appelé par la vue de connexion."""
        assert self._vue_connexion is not None
        try:
            utilisateur = self._application.authentification.connecter(email, mot_de_passe)
        except KampusBankError as erreur:
            self._vue_connexion.afficher_erreur(str(erreur))
            self._vue_connexion.vider_mot_de_passe()
            return
        self._ouvrir_espace(utilisateur)

    def inscrire(self, identite: FormulaireIdentite, mot_de_passe: str, confirmation: str) -> None:
        """Appelé par la vue d'inscription."""
        assert self._vue_inscription is not None
        if mot_de_passe != confirmation:
            self._vue_inscription.afficher_erreur("Les deux mots de passe ne sont pas identiques.")
            return
        try:
            utilisateur = self._application.authentification.inscrire(
                nom=identite.nom,
                prenom=identite.prenom,
                email=identite.email,
                telephone=identite.telephone,
                adresse=identite.adresse,
                date_naissance=lire_date(identite.date_naissance, "Date de naissance"),
                mot_de_passe=mot_de_passe,
            )
        except KampusBankError as erreur:
            self._vue_inscription.afficher_erreur(str(erreur))
            return
        self._vue_inscription.afficher_info(
            "Votre compte client a été créé. Vous pouvez maintenant vous connecter."
        )
        self.afficher_connexion(utilisateur.email)

    # --- Outils internes --------------------------------------------------------------

    def _ouvrir_espace(self, utilisateur: User) -> None:
        """Ouvre l'espace correspondant au rôle de l'utilisateur."""
        if utilisateur.admin:
            # L'espace administrateur sera branché à l'étape 7
            assert self._vue_connexion is not None
            self._application.authentification.deconnecter()
            self._vue_connexion.afficher_info("L'espace administrateur arrive à l'étape suivante.")
            return
        ControleurClient(
            self._fenetre, self._application, on_deconnexion=self.afficher_connexion
        ).demarrer()
