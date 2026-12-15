"""Contrôles partagés par plusieurs services.

Ces contrôles ont besoin du dépôt (ils consultent les données enregistrées) :
ils ne peuvent donc pas être dans le module de validation du domaine. Ils sont
écrits une seule fois ici et réutilisés par l'inscription, la modification de
profil et, plus tard, l'administration (EC5).
"""

from datetime import date

from kampusbank.domaine.exceptions import EmailDejaUtiliseError
from kampusbank.domaine.utilisateur import User
from kampusbank.domaine.validation import valider_email
from kampusbank.persistance.depot import Depot


def verifier_email_disponible(depot: Depot, email: str, sauf_id: int | None = None) -> str:
    """RG14 : vérifie que l'email est valide et qu'aucun AUTRE utilisateur ne l'utilise.

    ``sauf_id`` sert à la modification de profil : un utilisateur peut garder
    son propre email. Renvoie l'email nettoyé (en minuscules).
    """
    email_propre = valider_email(email)
    proprietaire = depot.trouver_utilisateur_par_email(email_propre)
    if proprietaire is not None and proprietaire.id != sauf_id:
        raise EmailDejaUtiliseError(f"L'email « {email_propre} » est déjà utilisé.")
    return email_propre


def modifier_informations(
    depot: Depot,
    utilisateur: User,
    nom: str,
    prenom: str,
    email: str,
    telephone: str,
    adresse: str,
    date_naissance: date,
) -> None:
    """Applique de nouvelles informations personnelles à un utilisateur.

    Utilisé par le client (modification de son profil) ET par l'administrateur
    (modification d'un client) : une seule version du code (EC5).

    Les setters de User valident chaque valeur. Le résultat n'est PAS
    enregistré : c'est à l'appelant de le faire si tout s'est bien passé.
    """
    utilisateur.email = verifier_email_disponible(depot, email, sauf_id=utilisateur.id)
    utilisateur.nom = nom
    utilisateur.prenom = prenom
    utilisateur.telephone = telephone
    utilisateur.adresse = adresse
    utilisateur.date_naissance = date_naissance
