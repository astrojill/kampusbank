"""Contrôleur de l'espace administrateur."""

from collections.abc import Callable

from kampusbank.assemblage import Application
from kampusbank.domaine.compte import CompteBancaire
from kampusbank.domaine.exceptions import KampusBankError
from kampusbank.domaine.transaction import LIBELLES_TYPES, TypeTransaction
from kampusbank.ihm.controleurs.profil import ControleurProfil
from kampusbank.ihm.fenetre import FenetrePrincipale
from kampusbank.ihm.presentation import (
    FormulaireIdentite,
    chiffres_cles,
    fiche_utilisateur,
    ligne_client,
    ligne_compte,
    ligne_transaction,
    nom_court,
)
from kampusbank.ihm.saisie import lire_date, lire_date_facultative
from kampusbank.ihm.vues.clients import VueClients, VueFicheClient
from kampusbank.ihm.vues.comptes_admin import VueTousLesComptes
from kampusbank.ihm.vues.espace import VueEspace
from kampusbank.ihm.vues.historique import VueHistorique
from kampusbank.ihm.vues.statistiques import VueStatistiques

# Choix du filtre "type" de l'historique : None = tous les types
TYPES_HISTORIQUE: list[TypeTransaction | None] = [None, *TypeTransaction]


class ControleurAdmin:
    """Gère tous les écrans de l'espace administrateur.

    ``self._rafraichir`` retient l'écran de comptes affiché (liste de tous les
    comptes, ou fiche d'un client) pour le remettre à jour après un blocage.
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
        self._profil: ControleurProfil | None = None
        self._vue_clients: VueClients | None = None
        self._vue_historique: VueHistorique | None = None
        self._id_compte_historique: int | None = None
        self._rafraichir: Callable[[], None] = self.afficher_comptes

    def demarrer(self) -> None:
        """Affiche l'espace administrateur, sur les statistiques."""
        admin = self._app.session.exiger_admin()
        self._espace = VueEspace(
            self._fenetre,
            titre_espace="Espace administrateur",
            nom_utilisateur=admin.prenom,
            menu=[
                ("Statistiques", self.afficher_statistiques),
                ("Clients", self.afficher_clients),
                ("Comptes", self.afficher_comptes),
                ("Mon profil", self.afficher_profil),
            ],
            on_deconnexion=self.deconnecter,
        )
        self._profil = ControleurProfil(self._app, self._espace)
        self._fenetre.afficher(self._espace)
        self.afficher_statistiques()

    def deconnecter(self) -> None:
        """Ferme la session et revient à l'écran de connexion."""
        self._app.authentification.deconnecter()
        self._on_deconnexion()

    def afficher_profil(self) -> None:
        """Écran "Mon profil" (géré par le contrôleur de profil partagé)."""
        assert self._profil is not None
        self._profil.afficher()

    # --- Statistiques -----------------------------------------------------------------

    def afficher_statistiques(self) -> None:
        """Nombre de clients, de comptes et sommes des dépôts."""
        try:
            statistiques = self._app.administration.statistiques()
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        espace = self._espace_actif()
        espace.afficher_contenu(VueStatistiques(espace.zone, chiffres_cles(statistiques)))

    # --- Clients ----------------------------------------------------------------------

    def afficher_clients(self) -> None:
        """Écran de recherche, avec tous les clients au départ."""
        espace = self._espace_actif()
        self._vue_clients = VueClients(
            espace.zone, on_rechercher=self.rechercher_clients, on_ouvrir_fiche=self.ouvrir_fiche
        )
        espace.afficher_contenu(self._vue_clients)
        self.rechercher_clients("", "", "")

    def rechercher_clients(self, nom: str, email: str, numero_compte: str) -> None:
        """Recherche combinée (les critères vides sont ignorés)."""
        assert self._vue_clients is not None
        try:
            clients = self._app.administration.rechercher_clients(nom, email, numero_compte)
            comptes = self._app.comptes.lister_tous_les_comptes()
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        self._vue_clients.afficher_clients(
            [
                ligne_client(client, sum(1 for c in comptes if c.proprietaire_id == client.id))
                for client in clients
            ]
        )

    def ouvrir_fiche(self, id_client: int | None, onglet_comptes: bool = False) -> None:
        """Fiche d'un client : informations et comptes."""
        espace = self._espace_actif()
        if id_client is None:
            espace.afficher_erreur("Sélectionnez d'abord un client dans la liste.")
            return
        try:
            client = self._app.administration.consulter_client(id_client)
            comptes = self._app.comptes.lister_comptes_du_client(id_client)
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        vue = VueFicheClient(
            espace.zone,
            fiche_utilisateur(client),
            [ligne_compte(compte, client.nom_complet) for compte in comptes],
            on_enregistrer=lambda identite: self.enregistrer_client(id_client, identite),
            on_supprimer=lambda: self.supprimer_client(id_client),
            on_retour=self.afficher_clients,
            on_bloquer=self.bloquer_compte,
            on_debloquer=self.debloquer_compte,
            on_historique=self.afficher_historique_compte,
        )
        espace.afficher_contenu(vue)
        if onglet_comptes:
            vue.montrer_onglet_comptes()
        # Après un blocage, on revient sur cette fiche, onglet des comptes
        self._rafraichir = lambda: self.ouvrir_fiche(id_client, onglet_comptes=True)

    def enregistrer_client(self, id_client: int, identite: FormulaireIdentite) -> None:
        """Enregistre les informations modifiées d'un client."""
        try:
            self._app.administration.modifier_client(
                id_client,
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
        self._espace_actif().afficher_info("Les informations du client ont été enregistrées.")
        self.ouvrir_fiche(id_client)

    def supprimer_client(self, id_client: int) -> None:
        """Supprime un client, après confirmation."""
        espace = self._espace_actif()
        if not espace.demander_confirmation(
            "Supprimer définitivement ce client et ses comptes ?\n"
            "Tous ses comptes doivent avoir un solde de 0,00 €."
        ):
            return
        try:
            self._app.administration.supprimer_client(id_client)
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        espace.afficher_info("Le client a été supprimé.")
        self.afficher_clients()

    # --- Comptes ------------------------------------------------------------------------

    def afficher_comptes(self) -> None:
        """Tous les comptes de la banque."""
        try:
            comptes = self._app.comptes.lister_tous_les_comptes()
            titulaires = {c.id: c.nom_complet for c in self._app.administration.lister_clients()}
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        espace = self._espace_actif()
        espace.afficher_contenu(
            VueTousLesComptes(
                espace.zone,
                [ligne_compte(c, titulaires.get(c.proprietaire_id, "?")) for c in comptes],
                on_bloquer=self.bloquer_compte,
                on_debloquer=self.debloquer_compte,
                on_historique=self.afficher_historique_compte,
            )
        )
        self._rafraichir = self.afficher_comptes

    def bloquer_compte(self, id_compte: int | None) -> None:
        """Bloque le compte sélectionné (RG7)."""
        if self._verifier_selection(id_compte):
            self._changer_blocage(self._app.comptes.bloquer_compte, id_compte, "bloqué")

    def debloquer_compte(self, id_compte: int | None) -> None:
        """Débloque le compte sélectionné."""
        if self._verifier_selection(id_compte):
            self._changer_blocage(self._app.comptes.debloquer_compte, id_compte, "débloqué")

    # --- Historique et annulation (RG13) ------------------------------------------------

    def afficher_historique_compte(self, id_compte: int | None) -> None:
        """Historique d'un compte, avec le bouton d'annulation."""
        if id_compte is None:
            self._espace_actif().afficher_erreur("Sélectionnez d'abord un compte dans la liste.")
            return
        compte = self._trouver_compte(id_compte)
        if compte is None:
            return
        self._id_compte_historique = id_compte
        espace = self._espace_actif()
        self._vue_historique = VueHistorique(
            espace.zone,
            [nom_court(compte)],
            ["Tous les types", *(LIBELLES_TYPES[t] for t in TypeTransaction)],
            on_filtrer=self.filtrer_historique,
            titre=f"Historique : {nom_court(compte)}",
            on_annuler=self.annuler_derniere_operation,
        )
        espace.afficher_contenu(self._vue_historique)
        self.filtrer_historique(0, 0, "", "")

    def filtrer_historique(
        self, _position_compte: int, position_type: int, debut: str, fin: str
    ) -> None:
        """Applique les filtres (le compte est toujours celui choisi)."""
        assert self._vue_historique is not None and self._id_compte_historique is not None
        type_transaction = TYPES_HISTORIQUE[position_type] if position_type > 0 else None
        try:
            transactions = self._app.operations.historique_d_un_compte(
                self._id_compte_historique,
                type_transaction=type_transaction,
                debut=lire_date_facultative(debut, "Date de début"),
                fin=lire_date_facultative(fin, "Date de fin"),
            )
            noms = {c.id: nom_court(c) for c in self._app.comptes.lister_tous_les_comptes()}
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        self._vue_historique.afficher_lignes([ligne_transaction(t, noms) for t in transactions])

    def annuler_derniere_operation(self) -> None:
        """RG13 : annule la dernière opération du compte affiché, après confirmation."""
        assert self._id_compte_historique is not None
        espace = self._espace_actif()
        if not espace.demander_confirmation(
            "Annuler la dernière opération de ce compte ?\nLes soldes seront restaurés."
        ):
            return
        try:
            self._app.operations.annuler_derniere_operation(self._id_compte_historique)
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        espace.afficher_info("La dernière opération a été annulée.")
        self.afficher_historique_compte(self._id_compte_historique)

    # --- Outils internes ------------------------------------------------------------------

    def _espace_actif(self) -> VueEspace:
        """L'espace administrateur affiché (il existe forcément après demarrer())."""
        assert self._espace is not None
        return self._espace

    def _erreur(self, erreur: KampusBankError) -> None:
        """Affiche le message d'une erreur métier (EC4)."""
        self._espace_actif().afficher_erreur(str(erreur))

    def _verifier_selection(self, id_compte: int | None) -> bool:
        """Affiche un message si aucun compte n'est sélectionné."""
        if id_compte is None:
            self._espace_actif().afficher_erreur("Sélectionnez d'abord un compte dans la liste.")
            return False
        return True

    def _changer_blocage(
        self, action: Callable[[int], CompteBancaire], id_compte: int | None, verbe: str
    ) -> None:
        """Bloque ou débloque un compte, puis remet l'écran à jour."""
        assert id_compte is not None
        try:
            compte = action(id_compte)
        except KampusBankError as erreur:
            self._erreur(erreur)
            return
        self._espace_actif().afficher_info(f"Le compte {compte.iban} a été {verbe}.")
        self._rafraichir()

    def _trouver_compte(self, id_compte: int) -> CompteBancaire | None:
        """Retrouve un compte parmi tous les comptes (None, avec un message, si introuvable)."""
        try:
            comptes = self._app.comptes.lister_tous_les_comptes()
        except KampusBankError as erreur:
            self._erreur(erreur)
            return None
        for compte in comptes:
            if compte.id == id_compte:
                return compte
        self._espace_actif().afficher_erreur("Ce compte n'existe plus.")
        return None
