"""Contrôles partagés par plusieurs services.

Ces contrôles ont besoin du dépôt (ils consultent les données enregistrées) :
ils ne peuvent donc pas être dans le module de validation du domaine. Ils sont
écrits une seule fois ici et réutilisés par l'inscription, la modification de
profil et, plus tard, l'administration (EC5).
"""

from kampusbank.domaine.exceptions import EmailDejaUtiliseError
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
