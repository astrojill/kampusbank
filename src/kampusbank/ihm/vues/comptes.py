"""Écran "Mes comptes" : liste, détail, ouverture et suppression."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.presentation import LigneCompte
from kampusbank.ihm.vues.base import ajouter_titre, creer_tableau
from kampusbank.ihm.vues.tableau_de_bord import COLONNES_COMPTES


class VueComptes(ttk.Frame):
    """Liste des comptes du client, avec le détail du compte sélectionné."""

    def __init__(
        self,
        parent: tk.Misc,
        comptes: list[LigneCompte],
        types_de_compte: list[str],
        on_detail: Callable[[int], None],
        on_ouvrir: Callable[[int], None],
        on_supprimer: Callable[[int | None], None],
    ) -> None:
        super().__init__(parent)
        self._on_detail = on_detail
        ajouter_titre(self, "Mes comptes")

        # --- Tableau des comptes (l'identifiant du compte sert d'identifiant de ligne)
        cadre, self._tableau = creer_tableau(self, COLONNES_COMPTES, hauteur=7)
        cadre.pack(fill="both", expand=True)
        for compte in comptes:
            self._tableau.insert(
                "",
                "end",
                iid=str(compte.id),
                values=(
                    compte.libelle,
                    compte.iban,
                    compte.solde,
                    compte.statut,
                    compte.date_creation,
                ),
            )
        self._tableau.bind("<<TreeviewSelect>>", lambda _evenement: self._selection_changee())

        # --- Détail du compte sélectionné
        detail = ttk.LabelFrame(self, text="Détail du compte")
        detail.pack(fill="x", pady=16)
        self._valeurs_detail: dict[str, ttk.Label] = {}
        for numero, (cle, titre) in enumerate(
            [
                ("libelle", "Type"),
                ("iban", "IBAN"),
                ("solde", "Solde"),
                ("statut", "Statut"),
                ("date_creation", "Date de création"),
            ]
        ):
            ttk.Label(detail, text=titre, style="Discret.TLabel").grid(
                row=numero, column=0, sticky="w", padx=(0, 16), pady=2
            )
            valeur = ttk.Label(detail, text="-")
            valeur.grid(row=numero, column=1, sticky="w", pady=2)
            self._valeurs_detail[cle] = valeur
        ttk.Label(
            detail, text="Sélectionnez un compte dans la liste.", style="Discret.TLabel"
        ).grid(row=5, column=0, columnspan=2, sticky="w", pady=(6, 0))

        # --- Actions
        actions = ttk.Frame(self)
        actions.pack(fill="x")
        ttk.Label(actions, text="Ouvrir un nouveau compte :").pack(side="left")
        self._types = ttk.Combobox(actions, values=types_de_compte, state="readonly", width=18)
        if types_de_compte:
            self._types.current(0)
        self._types.pack(side="left", padx=8)
        ttk.Button(
            actions,
            text="Ouvrir",
            style="Principal.TButton",
            command=lambda: on_ouvrir(self._types.current()),
        ).pack(side="left")
        ttk.Button(
            actions,
            text="Supprimer le compte sélectionné",
            style="Danger.TButton",
            command=lambda: on_supprimer(self._id_selectionne()),
        ).pack(side="right")

    def afficher_detail(self, compte: LigneCompte) -> None:
        """Affiche le détail d'un compte dans l'encadré."""
        for cle, etiquette in self._valeurs_detail.items():
            etiquette.configure(text=str(getattr(compte, cle)))

    def _id_selectionne(self) -> int | None:
        """Identifiant du compte sélectionné dans le tableau, ou None."""
        selection = self._tableau.selection()
        return int(selection[0]) if selection else None

    def _selection_changee(self) -> None:
        """Quand on clique sur une ligne, on demande son détail au contrôleur."""
        id_compte = self._id_selectionne()
        if id_compte is not None:
            self._on_detail(id_compte)
