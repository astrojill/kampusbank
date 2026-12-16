"""Fenêtre principale de l'application : elle affiche un écran à la fois."""

import tkinter as tk
import traceback
from tkinter import messagebox, ttk
from types import TracebackType

# Couleurs de l'application
COULEUR_PRINCIPALE = "#1e3a5f"
COULEUR_PRINCIPALE_CLAIRE = "#2d5286"
COULEUR_FOND = "#f4f6f9"
COULEUR_CARTE = "#ffffff"
COULEUR_TEXTE_DISCRET = "#5f6b7a"
COULEUR_CREDIT = "#1b7f3b"
COULEUR_DEBIT = "#b3261e"

POLICE = "Segoe UI"  # police de Windows ; ailleurs, Tkinter en choisit une proche


class FenetrePrincipale(tk.Tk):
    """La fenêtre de KampusBank.

    Elle ne contient aucune logique : elle sait seulement remplacer l'écran
    affiché par un autre (connexion, inscription, espace client...).
    """

    def __init__(self) -> None:
        super().__init__()
        self.title("KampusBank")
        self.geometry("1100x700")
        self.minsize(1000, 660)
        self.configure(bg=COULEUR_FOND)
        self._configurer_styles()
        self._ecran: ttk.Frame | None = None

    def afficher(self, ecran: ttk.Frame) -> None:
        """Remplace l'écran actuel par ``ecran``."""
        if self._ecran is not None:
            self._ecran.destroy()
        self._ecran = ecran
        ecran.pack(fill="both", expand=True)

    def report_callback_exception(
        self,
        exc: type[BaseException],
        val: BaseException,
        tb: TracebackType | None,
    ) -> None:
        """Appelée par Tkinter quand un clic provoque une erreur IMPRÉVUE.

        Les erreurs métier (KampusBankError) sont déjà attrapées par les
        contrôleurs. Ici, il s'agit d'un bug : on l'écrit dans le terminal pour
        le corriger, et on prévient l'utilisateur au lieu de ne rien afficher.
        """
        traceback.print_exception(exc, val, tb)
        messagebox.showerror(
            "KampusBank",
            f"Erreur inattendue : {val}\nL'action n'a pas pu aboutir.",
            parent=self,
        )

    def _configurer_styles(self) -> None:
        """Définit l'apparence des widgets ttk (couleurs, polices)."""
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure(".", font=(POLICE, 10), background=COULEUR_FOND)
        style.configure("TFrame", background=COULEUR_FOND)
        style.configure("TLabel", background=COULEUR_FOND)
        style.configure("Titre.TLabel", font=(POLICE, 18, "bold"), foreground=COULEUR_PRINCIPALE)
        style.configure("Discret.TLabel", foreground=COULEUR_TEXTE_DISCRET)
        style.configure("Grand.TLabel", font=(POLICE, 22, "bold"), foreground=COULEUR_PRINCIPALE)

        # Cartes blanches (écran de connexion, encadrés)
        style.configure("Carte.TFrame", background=COULEUR_CARTE, relief="solid", borderwidth=1)
        style.configure("CarteInterieur.TFrame", background=COULEUR_CARTE)
        style.configure("Carte.TLabel", background=COULEUR_CARTE)
        style.configure(
            "Logo.TLabel",
            background=COULEUR_CARTE,
            foreground=COULEUR_PRINCIPALE,
            font=(POLICE, 24, "bold"),
        )
        style.configure(
            "CarteDiscret.TLabel", background=COULEUR_CARTE, foreground=COULEUR_TEXTE_DISCRET
        )
        style.configure("TLabelframe", background=COULEUR_FOND, padding=12)
        style.configure(
            "TLabelframe.Label",
            background=COULEUR_FOND,
            foreground=COULEUR_PRINCIPALE,
            font=(POLICE, 11, "bold"),
        )

        # Boutons
        style.configure("TButton", padding=(12, 6))
        style.configure(
            "Principal.TButton",
            background=COULEUR_PRINCIPALE,
            foreground="white",
            font=(POLICE, 10, "bold"),
        )
        style.map(
            "Principal.TButton",
            background=[("active", COULEUR_PRINCIPALE_CLAIRE)],
            foreground=[("active", "white")],
        )
        style.configure(
            "Lien.TButton",
            background=COULEUR_CARTE,
            foreground=COULEUR_PRINCIPALE,
            borderwidth=0,
            relief="flat",
        )
        style.map("Lien.TButton", background=[("active", COULEUR_CARTE)])
        style.configure("Danger.TButton", foreground=COULEUR_DEBIT)

        # Tableaux
        style.configure("Treeview", rowheight=28, fieldbackground=COULEUR_CARTE)
        style.configure("Treeview.Heading", font=(POLICE, 10, "bold"))
        style.configure("TNotebook.Tab", padding=(16, 6))
