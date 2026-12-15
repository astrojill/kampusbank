"""Contrôleur de l'espace client."""

from collections.abc import Callable

from kampusbank.assemblage import Application
from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import KampusBankError
from kampusbank.domaine.transaction import LIBELLES_TYPES, TypeTransaction
from kampusbank.ihm.fenetre import FenetrePrincipale
from kampusbank.ihm.presentation import (
    FormulaireIdentite,
    fiche_utilisateur,
    formater_montant,
    ligne_compte,
    ligne_transaction,
    nom_court,
    total_soldes,
)
from kampusbank.ihm.saisie import lire_date, lire_date_facultative
from kampusbank.ihm.vues.comptes import VueComptes
from kampusbank.ihm.vues.espace import VueEspace
from kampusbank.ihm.vues.historique import VueHistorique
from kampusbank.ihm.vues.operations import VueOperations
from kampusbank.ihm.vues.profil import VueProfil
from kampusbank.ihm.vues.tableau_de_bord import VueTableauDeBord

# Choix du filtre "type" de l'historique : None = tous les types
TYPES_HISTORIQUE: list[TypeTransaction | None] = [None, *TypeTransaction]


class ControleurClient:
    """Gère tous les écrans de l'espace client.

    Les vues renvoient la POSITION d'un compte dans une liste déroulante ;
    ``self._comptes`` garde la liste affichée pour retrouver le vrai compte.
    """

    def __init__(
        self,
        fenetre: FenetrePrincipale,
        application: Application,
        on_deconnexion: Callable[[], None],
    ) -> None:
        self._fenetre = fenetre
        self._app = application
        self._on_deconnexion = on_deconnexion
        self._espace: VueEspace | None = None
        self._comptes: list[CompteBancaire] = []
        self._vue_comptes: VueComptes | None = None
        self._vue_operations: VueOperations | None = None
        self._vue_historique: VueHistorique | None = None
        self._vue_profil: VueProfil | None = None

    def demarrer(self) -> None:
        """Affiche l'espace client, sur le tableau de bord."""
        client = self._app.session.exiger_connexion()
        self._espace = VueEspace(
            self._fenetre,
            titre_espace="Espace client",
            nom_utilisateur=client.prenom,
            menu=[
                ("Tableau de bord", self.afficher_tableau_de_bord),
                ("Mes comptes", self.afficher_comptes),
                ("Opérations", self.afficher_operations),
                ("Historique", self.afficher_historique),
                ("Mon profil", self.afficher_profil),
            ],
            on_deconnexion=self.deconnecter,
        )
        self._fenetre.afficher(self._espace)
        self.afficher_tableau_de_bord()

    def deconnecter(self) -> None:
        """Ferme la session et revient à l'écran de connexion."""
        self._app.authentification.deconnecter()
        self._on_deconnexion()

    # --- Tableau de bord --------------------------------------------------------------

    def afficher_tableau_de_bord(self) -> None:
        """Informations personnelles et liste des comptes."""
        try:
            profil = self._app.profil.consulter_profil()
            comptes = self._app.comptes.lister_mes_comptes()
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        espace = self._espace_actif()
        espace.afficher_contenu(
            VueTableauDeBord(
                espace.zone,
                fiche_utilisateur(profil),
                [ligne_compte(compte) for compte in comptes],
                total_soldes(comptes),
            )
        )

    # --- Mes comptes ------------------------------------------------------------------

    def afficher_comptes(self) -> None:
        """Liste des comptes, détail, ouverture et suppression."""
        if not self._charger_comptes():
            return
        espace = self._espace_actif()
        self._vue_comptes = VueComptes(
            espace.zone,
            [ligne_compte(compte) for compte in self._comptes],
            [type_compte.libelle for type_compte in self._app.comptes.types_disponibles()],
            on_detail=self.consulter_compte,
            on_ouvrir=self.ouvrir_compte,
            on_supprimer=self.supprimer_compte,
        )
        espace.afficher_contenu(self._vue_comptes)

    def consulter_compte(self, id_compte: int) -> None:
        """Affiche le détail d'un compte."""
        assert self._vue_comptes is not None
        try:
            compte = self._app.comptes.consulter_compte(id_compte)
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        self._vue_comptes.afficher_detail(ligne_compte(compte))

    def ouvrir_compte(self, position_type: int) -> None:
        """Ouvre un compte du type choisi dans la liste."""
        types = self._app.comptes.types_disponibles()
        if not 0 <= position_type < len(types):
            self._espace_actif().afficher_erreur("Choisissez un type de compte.")
            return
        try:
            compte = self._app.comptes.ouvrir_compte(types[position_type].code)
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        self._espace_actif().afficher_info(f"{compte.libelle} ouvert.\nIBAN : {compte.iban}")
        self.afficher_comptes()

    def supprimer_compte(self, id_compte: int | None) -> None:
        """Supprime le compte sélectionné, après confirmation."""
        espace = self._espace_actif()
        if id_compte is None:
            espace.afficher_erreur("Sélectionnez d'abord un compte dans la liste.")
            return
        if not espace.demander_confirmation("Supprimer définitivement ce compte ?"):
            return
        try:
            self._app.comptes.supprimer_compte(id_compte)
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        espace.afficher_info("Le compte a été supprimé.")
        self.afficher_comptes()

    # --- Opérations -------------------------------------------------------------------

    def afficher_operations(self) -> None:
        """Formulaires de dépôt, retrait et virement."""
        if not self._charger_comptes():
            return
        espace = self._espace_actif()
        self._vue_operations = VueOperations(
            espace.zone,
            self._choix_comptes(),
            on_depot=self.deposer,
            on_retrait=self.retirer,
            on_virement_interne=self.virer_entre_mes_comptes,
            on_virement_iban=self.virer_vers_iban,
        )
        espace.afficher_contenu(self._vue_operations)

    def deposer(self, position: int, montant: str, libelle: str) -> None:
        """Dépôt sur le compte choisi."""
        id_compte = self._id_compte(position)
        if id_compte is None:
            return
        try:
            transaction = self._app.operations.deposer(id_compte, montant, libelle)
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        self._operation_reussie(f"Dépôt de {formater_montant(transaction.montant)} effectué.")

    def retirer(self, position: int, montant: str, libelle: str) -> None:
        """Retrait sur le compte choisi."""
        id_compte = self._id_compte(position)
        if id_compte is None:
            return
        try:
            transaction = self._app.operations.retirer(id_compte, montant, libelle)
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        self._operation_reussie(f"Retrait de {formater_montant(transaction.montant)} effectué.")

    def virer_entre_mes_comptes(
        self, position_source: int, position_destination: int, montant: str, libelle: str
    ) -> None:
        """Virement entre deux comptes du client."""
        id_source = self._id_compte(position_source)
        id_destination = self._id_compte(position_destination)
        if id_source is None or id_destination is None:
            return
        try:
            emis, _recu = self._app.operations.virer_entre_mes_comptes(
                id_source, id_destination, montant, libelle
            )
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        self._operation_reussie(f"Virement de {formater_montant(emis.montant)} effectué.")

    def virer_vers_iban(self, position_source: int, iban: str, montant: str, libelle: str) -> None:
        """Virement vers un IBAN (par exemple le compte d'un autre client)."""
        id_source = self._id_compte(position_source)
        if id_source is None:
            return
        try:
            emis, _recu = self._app.operations.virer_vers_iban(id_source, iban, montant, libelle)
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        self._operation_reussie(f"Virement de {formater_montant(emis.montant)} effectué.")

    # --- Historique -------------------------------------------------------------------

    def afficher_historique(self) -> None:
        """Historique de toutes les transactions du client, avec filtres."""
        if not self._charger_comptes():
            return
        espace = self._espace_actif()
        self._vue_historique = VueHistorique(
            espace.zone,
            ["Tous mes comptes", *self._choix_comptes()],
            ["Tous les types", *(LIBELLES_TYPES[t] for t in TypeTransaction)],
            on_filtrer=self.filtrer_historique,
        )
        espace.afficher_contenu(self._vue_historique)
        self.filtrer_historique(0, 0, "", "")

    def filtrer_historique(
        self, position_compte: int, position_type: int, debut: str, fin: str
    ) -> None:
        """Applique les filtres choisis (position 0 = pas de filtre)."""
        assert self._vue_historique is not None
        id_compte = self._comptes[position_compte - 1].id if position_compte > 0 else None
        type_transaction = TYPES_HISTORIQUE[position_type] if position_type > 0 else None
        try:
            transactions = self._app.operations.historique(
                id_compte=id_compte,
                type_transaction=type_transaction,
                debut=lire_date_facultative(debut, "Date de début"),
                fin=lire_date_facultative(fin, "Date de fin"),
            )
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        noms = {compte.id: nom_court(compte) for compte in self._comptes}
        self._vue_historique.afficher_lignes([ligne_transaction(t, noms) for t in transactions])

    # --- Profil -----------------------------------------------------------------------

    def afficher_profil(self) -> None:
        """Formulaire du profil, pré-rempli."""
        try:
            profil = self._app.profil.consulter_profil()
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        espace = self._espace_actif()
        self._vue_profil = VueProfil(
            espace.zone,
            fiche_utilisateur(profil),
            on_enregistrer=self.enregistrer_profil,
            on_changer_mot_de_passe=self.changer_mot_de_passe,
        )
        espace.afficher_contenu(self._vue_profil)

    def enregistrer_profil(self, identite: FormulaireIdentite) -> None:
        """Enregistre les nouvelles informations personnelles."""
        try:
            client = self._app.profil.modifier_profil(
                nom=identite.nom,
                prenom=identite.prenom,
                email=identite.email,
                telephone=identite.telephone,
                adresse=identite.adresse,
                date_naissance=lire_date(identite.date_naissance, "Date de naissance"),
            )
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        espace = self._espace_actif()
        espace.changer_nom(client.prenom)
        espace.afficher_info("Vos informations ont été enregistrées.")
        self.afficher_profil()

    def changer_mot_de_passe(self, ancien: str, nouveau: str, confirmation: str) -> None:
        """Change le mot de passe du client."""
        assert self._vue_profil is not None
        espace = self._espace_actif()
        if nouveau != confirmation:
            espace.afficher_erreur("Les deux nouveaux mots de passe ne sont pas identiques.")
            return
        try:
            self._app.profil.changer_mot_de_passe(ancien, nouveau)
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        self._vue_profil.vider_mots_de_passe()
        espace.afficher_info("Votre mot de passe a été changé.")

    # --- Outils internes --------------------------------------------------------------

    def _espace_actif(self) -> VueEspace:
        """L'espace client affiché (il existe forcément après demarrer())."""
        assert self._espace is not None
        return self._espace

    def _erreur(self, erreur: KampusBankError) -> None:
        """Affiche le message d'une erreur métier (EC4)."""
        self._espace_actif().afficher_erreur(str(erreur))

    def _charger_comptes(self) -> bool:
        """Relit les comptes du client. Renvoie False (après un message) en cas d'erreur."""
        try:
            self._comptes = self._app.comptes.lister_mes_comptes()
        except KampusBankError as erreur:
            self._erreur(erreur)
            return False
        return True

    def _choix_comptes(self) -> list[str]:
        """Textes des comptes pour les listes déroulantes, dans l'ordre de ``self._comptes``."""
        return [ligne_compte(compte).texte_choix for compte in self._comptes]

    def _id_compte(self, position: int) -> int | None:
        """Identifiant du compte choisi dans une liste déroulante, ou None (avec un message)."""
        if 0 <= position < len(self._comptes):
            return self._comptes[position].id
        self._espace_actif().afficher_erreur("Choisissez un compte.")
        return None

    def _operation_reussie(self, message: str) -> None:
        """Après une opération : message, puis mise à jour des soldes affichés."""
        assert self._vue_operations is not None
        self._espace_actif().afficher_info(message)
        if self._charger_comptes():
            self._vue_operations.actualiser(self._choix_comptes())
