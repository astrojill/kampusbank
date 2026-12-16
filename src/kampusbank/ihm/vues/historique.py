"""Écran "Historique" : transactions filtrables par compte, type et période."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from kampusbank.ihm.presentation import LigneTransaction
from kampusbank.ihm.vues.base import Colonne, ajouter_titre, creer_tableau, vider_tableau

COLONNES_TRANSACTIONS: list[Colonne] = [
    ("date", "Date", 115, "w"),
    ("compte", "Compte", 175, "w"),
    ("type", "Type", 105, "w"),
    ("libelle", "Libellé", 205, "w"),
    ("montant", "Montant", 105, "e"),
]


class VueHistorique(ttk.Frame):
    """Filtres en haut, tableau des transactions en dessous.

    ``on_filtrer`` reçoit : position du compte choisi (0 = tous), position du
    type choisi (0 = tous), date de début et date de fin (texte, éventuellement vide).

    Si ``on_annuler`` est donné (espace administrateur), un bouton
    "Annuler la dernière opération" est ajouté (RG13).
    """

    def __init__(
        self,
        parent: tk.Misc,
        comptes: list[str],
        types: list[str],
        on_filtrer: Callable[[int, int, str, str], None],
        titre: str = "Historique des transactions",
        on_annuler: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self._on_filtrer = on_filtrer
        ajouter_titre(self, titre)

        filtres = ttk.LabelFrame(self, text="Filtres")
        filtres.pack(fill="x", pady=(0, 12))

        ttk.Label(filtres, text="Compte").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self._compte = ttk.Combobox(filtres, values=comptes, state="readonly", width=48)
        self._compte.current(0)
        self._compte.grid(row=0, column=1, sticky="w")

        ttk.Label(filtres, text="Type").grid(row=0, column=2, sticky="w", padx=(16, 8))
        self._type = ttk.Combobox(filtres, values=types, state="readonly", width=16)
        self._type.current(0)
        self._type.grid(row=0, column=3, sticky="w")

        ttk.Label(filtres, text="Du").grid(row=1, column=0, sticky="w", pady=(8, 0))
        periode = ttk.Frame(filtres)
        periode.grid(row=1, column=1, columnspan=3, sticky="w", pady=(8, 0))
        self._debut = ttk.Entry(periode, width=12)
        self._debut.pack(side="left")
        ttk.Label(periode, text="au").pack(side="left", padx=8)
        self._fin = ttk.Entry(periode, width=12)
        self._fin.pack(side="left")
        ttk.Label(periode, text="(JJ/MM/AAAA, facultatif)", style="Discret.TLabel").pack(
            side="left", padx=(12, 0)
        )

        boutons = ttk.Frame(filtres)
        boutons.grid(row=2, column=1, columnspan=3, sticky="w", pady=(12, 0))
        ttk.Button(boutons, text="Filtrer", style="Principal.TButton", command=self._filtrer).pack(
            side="left"
        )
        ttk.Button(boutons, text="Tout afficher", command=self._reinitialiser).pack(
            side="left", padx=(8, 0)
        )

        cadre, self._tableau = creer_tableau(self, COLONNES_TRANSACTIONS, hauteur=12)
        cadre.pack(fill="both", expand=True)
        bas = ttk.Frame(self)
        bas.pack(fill="x", pady=(6, 0))
        self._compteur = ttk.Label(bas, text="", style="Discret.TLabel")
        self._compteur.pack(side="left")
        if on_annuler is not None:
            ttk.Button(
                bas,
                text="Annuler la dernière opération",
                style="Danger.TButton",
                command=on_annuler,
            ).pack(side="right")

    def afficher_lignes(self, lignes: list[LigneTransaction]) -> None:
        """Remplace le contenu du tableau par ces transactions."""
        vider_tableau(self._tableau)
        for ligne in lignes:
            self._tableau.insert(
                "",
                "end",
                values=(ligne.date, ligne.compte, ligne.type, ligne.libelle, ligne.montant),
                tags=("credit" if ligne.est_credit else "debit",),
            )
        self._compteur.configure(text=f"{len(lignes)} transaction(s)")

    def _filtrer(self) -> None:
        """Transmet les filtres choisis au contrôleur."""
        self._on_filtrer(
            self._compte.current(), self._type.current(), self._debut.get(), self._fin.get()
        )

    def _reinitialiser(self) -> None:
        """Remet tous les filtres à zéro, puis filtre."""
        self._compte.current(0)
        self._type.current(0)
        self._debut.delete(0, "end")
        self._fin.delete(0, "end")
        self._filtrer()
