"""Écrans "Clients" de l'administrateur : recherche et fiche d'un client."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.presentation import (
    FicheUtilisateur,
    FormulaireIdentite,
    LigneClient,
    LigneCompte,
)
from kampusbank.ihm.vues.base import (
    Colonne,
    ajouter_champ,
    ajouter_titre,
    creer_tableau,
    vider_champs,
    vider_tableau,
)
from kampusbank.ihm.vues.comptes_admin import ActionCompte, CadreComptesAdmin
from kampusbank.ihm.vues.formulaire import CadreIdentite

COLONNES_CLIENTS: list[Colonne] = [
    ("nom", "Nom", 140, "w"),
    ("prenom", "Prénom", 130, "w"),
    ("email", "Email", 250, "w"),
    ("telephone", "Téléphone", 110, "w"),
    ("comptes", "Comptes", 70, "e"),
]


class VueClients(ttk.Frame):
    """Recherche combinée et liste des clients."""

    def __init__(
        self,
        parent: tk.Misc,
        on_rechercher: Callable[[str, str, str], None],
        on_ouvrir_fiche: Callable[[int | None], None],
    ) -> None:
        super().__init__(parent)
        self._on_rechercher = on_rechercher
        ajouter_titre(self, "Clients")

        recherche = ttk.LabelFrame(self, text="Rechercher un client")
        recherche.pack(fill="x", pady=(0, 12))
        self._nom = ajouter_champ(recherche, "Nom ou prénom", 0, largeur=28)
        self._email = ajouter_champ(recherche, "Email", 1, largeur=28)
        self._numero = ajouter_champ(recherche, "Numéro de compte (IBAN)", 2, largeur=28)
        boutons = ttk.Frame(recherche)
        boutons.grid(row=0, column=2, rowspan=3, sticky="n", padx=(24, 0), pady=4)
        ttk.Button(
            boutons, text="Rechercher", style="Principal.TButton", command=self._rechercher
        ).pack(fill="x")
        ttk.Button(boutons, text="Tout afficher", command=self._tout_afficher).pack(
            fill="x", pady=(6, 0)
        )
        ttk.Label(
            recherche,
            text="Les critères remplis sont combinés. Un morceau suffit (« mart », « 3066 »).",
            style="Discret.TLabel",
        ).grid(row=3, column=0, columnspan=3, sticky="w", pady=(6, 0))
        for champ in (self._nom, self._email, self._numero):
            champ.bind("<Return>", lambda _evenement: self._rechercher())

        cadre, self._tableau = creer_tableau(self, COLONNES_CLIENTS, hauteur=9)
        cadre.pack(fill="both", expand=True)
        self._tableau.bind("<Double-1>", lambda _evenement: on_ouvrir_fiche(self._id_selectionne()))

        bas = ttk.Frame(self)
        bas.pack(fill="x", pady=(8, 0))
        self._compteur = ttk.Label(bas, text="", style="Discret.TLabel")
        self._compteur.pack(side="left")
        ttk.Button(
            bas,
            text="Ouvrir la fiche du client",
            style="Principal.TButton",
            command=lambda: on_ouvrir_fiche(self._id_selectionne()),
        ).pack(side="right")

    def afficher_clients(self, clients: list[LigneClient]) -> None:
        """Remplace le contenu de la liste."""
        vider_tableau(self._tableau)
        for client in clients:
            self._tableau.insert(
                "",
                "end",
                iid=str(client.id),
                values=(
                    client.nom,
                    client.prenom,
                    client.email,
                    client.telephone,
                    client.nombre_comptes,
                ),
            )
        self._compteur.configure(text=f"{len(clients)} client(s)")

    def _rechercher(self) -> None:
        """Transmet les critères au contrôleur."""
        self._on_rechercher(self._nom.get(), self._email.get(), self._numero.get())

    def _tout_afficher(self) -> None:
        """Vide les critères, puis recherche (donc affiche tout)."""
        vider_champs(self._nom, self._email, self._numero)
        self._rechercher()

    def _id_selectionne(self) -> int | None:
        """Identifiant du client sélectionné, ou None."""
        selection = self._tableau.selection()
        return int(selection[0]) if selection else None


class VueFicheClient(ttk.Frame):
    """Fiche d'un client : ses informations (modifiables) et ses comptes."""

    def __init__(
        self,
        parent: tk.Misc,
        fiche: FicheUtilisateur,
        comptes: list[LigneCompte],
        on_enregistrer: Callable[[FormulaireIdentite], None],
        on_supprimer: Callable[[], None],
        on_retour: Callable[[], None],
        on_bloquer: ActionCompte,
        on_debloquer: ActionCompte,
        on_historique: ActionCompte,
    ) -> None:
        super().__init__(parent)

        haut = ttk.Frame(self)
        haut.pack(fill="x", pady=(0, 12))
        ttk.Label(haut, text=f"Client : {fiche.nom_complet}", style="Titre.TLabel").pack(
            side="left"
        )
        ttk.Button(haut, text="Retour à la liste", command=on_retour).pack(side="right")

        onglets = ttk.Notebook(self)
        onglets.pack(fill="both", expand=True)

        # --- Onglet "Informations"
        infos = ttk.Frame(onglets, padding=20)
        onglets.add(infos, text="Informations")
        self._identite = CadreIdentite(infos)
        self._identite.pack(fill="x")
        self._identite.remplir(fiche)
        ttk.Button(
            infos,
            text="Enregistrer les modifications",
            style="Principal.TButton",
            command=lambda: on_enregistrer(self._identite.lire()),
        ).pack(anchor="e", pady=(16, 0))

        # --- Onglet "Comptes"
        cadre_comptes = ttk.Frame(onglets, padding=20)
        onglets.add(cadre_comptes, text=f"Comptes ({len(comptes)})")
        CadreComptesAdmin(
            cadre_comptes,
            comptes,
            on_bloquer,
            on_debloquer,
            on_historique,
            hauteur=8,
            avec_titulaire=False,
        ).pack(fill="both", expand=True)

        ttk.Button(
            self, text="Supprimer ce client", style="Danger.TButton", command=on_supprimer
        ).pack(anchor="e", pady=(12, 0))
        self._onglets = onglets

    def montrer_onglet_comptes(self) -> None:
        """Affiche directement l'onglet des comptes (après un blocage par exemple)."""
        # Les annotations de type fournies avec tkinter n'ont pas cette méthode :
        # on dit à mypy de ne pas la vérifier.
        self._onglets.select(1)  # type: ignore[no-untyped-call]
