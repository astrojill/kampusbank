"""Écran "Tableau de bord" du client : ses informations et ses comptes."""

import tkinter as tk
from tkinter import ttk

from kampusbank.ihm.presentation import FicheUtilisateur, LigneCompte
from kampusbank.ihm.vues.base import Colonne, ajouter_titre, creer_tableau

COLONNES_COMPTES: list[Colonne] = [
    ("type", "Type", 130, "w"),
    ("iban", "IBAN", 270, "w"),
    ("solde", "Solde", 110, "e"),
    ("statut", "Statut", 70, "w"),
    ("date", "Ouvert le", 125, "w"),
]


class VueTableauDeBord(ttk.Frame):
    """Informations personnelles, total des avoirs et liste des comptes."""

    def __init__(
        self, parent: tk.Misc, fiche: FicheUtilisateur, comptes: list[LigneCompte], total: str
    ) -> None:
        super().__init__(parent)
        ajouter_titre(self, "Tableau de bord")

        haut = ttk.Frame(self)
        haut.pack(fill="x", pady=(0, 20))

        infos = ttk.LabelFrame(haut, text="Mes informations")
        infos.pack(side="left", fill="both", expand=True, padx=(0, 16))
        lignes = [
            ("Nom", fiche.nom_complet),
            ("Email", fiche.email),
            ("Téléphone", fiche.telephone),
            ("Adresse", fiche.adresse),
            ("Date de naissance", fiche.date_naissance),
        ]
        for numero, (titre, valeur) in enumerate(lignes):
            ttk.Label(infos, text=titre, style="Discret.TLabel").grid(
                row=numero, column=0, sticky="w", padx=(0, 16), pady=2
            )
            ttk.Label(infos, text=valeur).grid(row=numero, column=1, sticky="w", pady=2)

        avoirs = ttk.LabelFrame(haut, text="Mes avoirs")
        avoirs.pack(side="left", fill="both")
        ttk.Label(avoirs, text=total, style="Grand.TLabel").pack(anchor="w", pady=(8, 4))
        ttk.Label(avoirs, text=f"sur {len(comptes)} compte(s)", style="Discret.TLabel").pack(
            anchor="w"
        )

        ttk.Label(self, text="Mes comptes", style="TLabelframe.Label").pack(anchor="w")
        cadre, tableau = creer_tableau(self, COLONNES_COMPTES, hauteur=8)
        cadre.pack(fill="both", expand=True, pady=(6, 0))
        for compte in comptes:
            tableau.insert(
                "",
                "end",
                values=(
                    compte.libelle,
                    compte.iban,
                    compte.solde,
                    compte.statut,
                    compte.date_creation,
                ),
            )
        if not comptes:
            ttk.Label(
                self,
                text="Vous n'avez pas encore de compte : ouvrez-en un dans « Mes comptes ».",
                style="Discret.TLabel",
            ).pack(anchor="w", pady=8)
