"""Contrôleur du profil, partagé par l'espace client et l'espace administrateur.

Les deux espaces ont un écran "Mon profil" identique : plutôt que de recopier
le code dans les deux contrôleurs, ils utilisent celui-ci (EC5).
"""

from kampusbank.assemblage import Application
from kampusbank.domaine.exceptions import KampusBankError
from kampusbank.ihm.presentation import FormulaireIdentite, fiche_utilisateur
from kampusbank.ihm.saisie import lire_date
from kampusbank.ihm.vues.espace import VueEspace
from kampusbank.ihm.vues.profil import VueProfil


class ControleurProfil:
    """Affiche le profil de l'utilisateur connecté et enregistre ses modifications."""

    def __init__(self, application: Application, espace: VueEspace) -> None:
        self._app = application
        self._espace = espace
        self._vue: VueProfil | None = None

    def afficher(self) -> None:
        """Formulaire du profil, pré-rempli."""
        try:
            profil = self._app.profil.consulter_profil()
        except KampusBankError as erreur:
            self._espace.afficher_erreur(str(erreur))
            return
        self._vue = VueProfil(
            self._espace.zone,
            fiche_utilisateur(profil),
            on_enregistrer=self.enregistrer,
            on_changer_mot_de_passe=self.changer_mot_de_passe,
        )
        self._espace.afficher_contenu(self._vue)

    def enregistrer(self, identite: FormulaireIdentite) -> None:
        """Enregistre les nouvelles informations personnelles."""
        try:
            utilisateur = self._app.profil.modifier_profil(
                nom=identite.nom,
                prenom=identite.prenom,
                email=identite.email,
                telephone=identite.telephone,
                adresse=identite.adresse,
                date_naissance=lire_date(identite.date_naissance, "Date de naissance"),
            )
        except KampusBankError as erreur:
            self._espace.afficher_erreur(str(erreur))
            return
        self._espace.changer_nom(utilisateur.prenom)
        self._espace.afficher_info("Vos informations ont été enregistrées.")
        self.afficher()

    def changer_mot_de_passe(self, ancien: str, nouveau: str, confirmation: str) -> None:
        """Change le mot de passe de l'utilisateur connecté."""
        assert self._vue is not None
        if nouveau != confirmation:
            self._espace.afficher_erreur("Les deux nouveaux mots de passe ne sont pas identiques.")
            return
        try:
            self._app.profil.changer_mot_de_passe(ancien, nouveau)
        except KampusBankError as erreur:
            self._espace.afficher_erreur(str(erreur))
            return
        self._vue.vider_mots_de_passe()
        self._espace.afficher_info("Votre mot de passe a été changé.")
