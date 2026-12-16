"""Écran "Statistiques" de l'administrateur."""

import tkinter as tk
from tkinter import ttk

from kampusbank.ihm.presentation import ChiffresCles
from kampusbank.ihm.vues.base import ajouter_titre


class VueStatistiques(ttk.Frame):
    """Quatre chiffres clés, chacun dans une carte."""

    def __init__(self, parent: tk.Misc, chiffres: ChiffresCles) -> None:
        super().__init__(parent)
        ajouter_titre(self, "Statistiques de la banque")

        grille = ttk.Frame(self)
        grille.pack(fill="x")
        cartes = [
            ("Clients", chiffres.nombre_clients, "clients inscrits"),
            ("Comptes bancaires", chiffres.nombre_comptes, "comptes ouverts"),
            (
                "Total des dépôts",
                chiffres.total_operations_depot,
                "somme de toutes les opérations de dépôt",
            ),
            (
                "Total des soldes",
                chiffres.total_soldes,
                "argent détenu pour les clients (somme des soldes)",
            ),
        ]
        for numero, (titre, valeur, explication) in enumerate(cartes):
            carte = ttk.Frame(grille, style="Carte.TFrame", padding=20)
            carte.grid(row=numero // 2, column=numero % 2, sticky="nsew", padx=8, pady=8)
            ttk.Label(carte, text=titre, style="CarteDiscret.TLabel").pack(anchor="w")
            ttk.Label(carte, text=valeur, style="Logo.TLabel").pack(anchor="w", pady=(6, 2))
            ttk.Label(carte, text=explication, style="CarteDiscret.TLabel").pack(anchor="w")
        grille.columnconfigure(0, weight=1, uniform="cartes")
        grille.columnconfigure(1, weight=1, uniform="cartes")
