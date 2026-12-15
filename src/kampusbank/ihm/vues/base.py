"""Outils communs à toutes les vues : messages, champs de saisie, tableaux."""

import tkinter as tk
from tkinter import messagebox, ttk

from kampusbank.ihm.fenetre import COULEUR_CREDIT, COULEUR_DEBIT

# Une colonne de tableau : (identifiant, titre, largeur en pixels, alignement "w" ou "e")
Colonne = tuple[str, str, int, str]


class VueBase(ttk.Frame):
    """Classe mère des écrans : elle sait afficher des messages à l'utilisateur."""

    def afficher_erreur(self, message: str) -> None:
        """Affiche une boîte de dialogue d'erreur."""
        messagebox.showerror("KampusBank", message, parent=self)

    def afficher_info(self, message: str) -> None:
        """Affiche une boîte de dialogue d'information."""
        messagebox.showinfo("KampusBank", message, parent=self)

    def demander_confirmation(self, message: str) -> bool:
        """Pose une question Oui / Non et renvoie True si l'utilisateur répond Oui."""
        return messagebox.askyesno("Confirmation", message, parent=self)


def ajouter_titre(parent: tk.Misc, texte: str) -> None:
    """Ajoute le titre d'un écran, en haut."""
    ttk.Label(parent, text=texte, style="Titre.TLabel").pack(anchor="w", pady=(0, 16))


def ajouter_champ(
    parent: tk.Misc,
    texte: str,
    ligne: int,
    masque: bool = False,
    largeur: int = 34,
    style_label: str = "TLabel",
) -> ttk.Entry:
    """Ajoute une étiquette et une zone de saisie sur une ligne d'une grille.

    ``masque=True`` cache le texte saisi (mots de passe).
    """
    ttk.Label(parent, text=texte, style=style_label).grid(
        row=ligne, column=0, sticky="w", padx=(0, 12), pady=4
    )
    entree = ttk.Entry(parent, width=largeur, show="•" if masque else "")
    entree.grid(row=ligne, column=1, sticky="ew", pady=4)
    return entree


def ajouter_liste_deroulante(
    parent: tk.Misc, texte: str, ligne: int, choix: list[str], largeur: int = 60
) -> ttk.Combobox:
    """Ajoute une étiquette et une liste déroulante (premier choix sélectionné)."""
    ttk.Label(parent, text=texte).grid(row=ligne, column=0, sticky="w", padx=(0, 12), pady=4)
    liste = ttk.Combobox(parent, values=choix, state="readonly", width=largeur)
    if choix:
        liste.current(0)
    liste.grid(row=ligne, column=1, sticky="w", pady=4)
    return liste


def creer_tableau(
    parent: tk.Misc, colonnes: list[Colonne], hauteur: int = 10
) -> tuple[ttk.Frame, ttk.Treeview]:
    """Crée un tableau (Treeview) avec barre de défilement.

    Renvoie le cadre (à placer avec pack ou grid) et le tableau (à remplir).
    Les lignes peuvent recevoir les "tags" credit (vert) et debit (rouge).
    """
    cadre = ttk.Frame(parent)
    tableau = ttk.Treeview(
        cadre,
        columns=[colonne[0] for colonne in colonnes],
        show="headings",
        height=hauteur,
        selectmode="browse",
    )
    for identifiant, titre, largeur, alignement in colonnes:
        tableau.heading(identifiant, text=titre, anchor="w" if alignement == "w" else "e")
        tableau.column(identifiant, width=largeur, anchor="w" if alignement == "w" else "e")
    tableau.tag_configure("credit", foreground=COULEUR_CREDIT)
    tableau.tag_configure("debit", foreground=COULEUR_DEBIT)

    barre = ttk.Scrollbar(cadre, orient="vertical", command=tableau.yview)
    tableau.configure(yscrollcommand=barre.set)
    tableau.pack(side="left", fill="both", expand=True)
    barre.pack(side="right", fill="y")
    return cadre, tableau


def vider_tableau(tableau: ttk.Treeview) -> None:
    """Supprime toutes les lignes d'un tableau."""
    for ligne in tableau.get_children():
        tableau.delete(ligne)


def vider_champs(*champs: ttk.Entry) -> None:
    """Efface le texte de plusieurs zones de saisie."""
    for champ in champs:
        champ.delete(0, "end")
