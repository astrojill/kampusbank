"""Exceptions métier de KampusBank (EC4).

Toutes les exceptions dérivent de KampusBankError. Ainsi l'interface peut
attraper n'importe quelle erreur métier avec un seul ``except KampusBankError``
et afficher son message à l'utilisateur.

Elles sont regroupées par famille :
- données invalides (RG14 à RG17) ;
- authentification et accès (RG2, RG3) ;
- comptes et opérations (RG6 à RG13) ;
- persistance (EC6) ;
- configuration (EC7).
Les familles d'opérations sont utilisées à partir des étapes suivantes.
"""


class KampusBankError(Exception):
    """Exception commune à toutes les erreurs métier de KampusBank."""


# --- Données invalides (RG14 à RG17) ---------------------------------------


class DonneeInvalideError(KampusBankError):
    """Une donnée saisie ne respecte pas son format."""


class ChampObligatoireError(DonneeInvalideError):
    """Un champ obligatoire est vide."""


class EmailInvalideError(DonneeInvalideError):
    """RG14 : l'email n'a pas un format valide."""


class EmailDejaUtiliseError(DonneeInvalideError):
    """RG14 : l'email est déjà utilisé par un autre utilisateur."""


class TelephoneInvalideError(DonneeInvalideError):
    """RG15 : le téléphone ne contient pas exactement 10 chiffres."""


class MotDePasseInvalideError(DonneeInvalideError):
    """RG16 : le mot de passe est trop faible."""


class DateNaissanceInvalideError(DonneeInvalideError):
    """La date de naissance est absente ou dans le futur."""


class MontantInvalideError(DonneeInvalideError):
    """RG17 : le montant n'est pas un nombre positif à 2 décimales au maximum."""


class IbanInvalideError(DonneeInvalideError):
    """RG4 : l'IBAN n'a pas le format FR76-KPBK-XXXX-XXXX-XXXX-XXXX-XXX."""


class TypeCompteInconnuError(DonneeInvalideError):
    """Le type de compte demandé n'existe pas."""


# --- Authentification et accès (RG2, RG3) ----------------------------------


class AuthentificationError(KampusBankError):
    """Email ou mot de passe incorrect."""


class UtilisateurBloqueError(KampusBankError):
    """RG3 : trop d'échecs de connexion, l'utilisateur est bloqué temporairement."""


class AccesRefuseError(KampusBankError):
    """RG2 : action réservée à un utilisateur connecté ou à un administrateur."""


class UtilisateurIntrouvableError(KampusBankError):
    """Aucun utilisateur ne correspond à la recherche."""


# --- Comptes et opérations (RG6 à RG13) ------------------------------------


class CompteIntrouvableError(KampusBankError):
    """Aucun compte ne correspond à l'identifiant ou à l'IBAN donné."""


class CompteBloqueError(KampusBankError):
    """RG7 : le compte est bloqué, aucune transaction n'est possible."""


class CompteNonVideError(KampusBankError):
    """RG6 : un compte ne peut être supprimé que si son solde vaut 0,00 €."""


class SoldeInsuffisantError(KampusBankError):
    """RG9, RG10 : le solde ne permet pas l'opération."""


class OperationInvalideError(KampusBankError):
    """L'opération ne respecte pas une règle (montant minimum, plafond...)."""


class PlafondCompteDepasseError(OperationInvalideError):
    """Le solde dépasserait le plafond autorisé pour ce type de compte."""


class AnnulationImpossibleError(KampusBankError):
    """RG13 : il n'y a aucune opération à annuler sur ce compte."""


# --- Persistance (EC6) ------------------------------------------------------


class PersistanceError(KampusBankError):
    """Le fichier de données est illisible ou abîmé."""


# --- Configuration (EC7) ----------------------------------------------------


class ConfigurationError(KampusBankError):
    """Le fichier de configuration est absent ou incomplet."""
