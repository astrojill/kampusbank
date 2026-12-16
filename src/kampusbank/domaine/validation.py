"""Validation centralisée des données (EC5).

Les règles RG14 à RG17 (et le format d'IBAN de la RG4) sont écrites UNE SEULE
FOIS, ici. Elles sont réutilisées
par l'inscription, la modification de profil et les opérations bancaires :
pas de copier-coller.

Chaque fonction :
- reçoit la valeur saisie ;
- lève une exception métier si la valeur est invalide ;
- sinon renvoie la valeur "nettoyée" (espaces retirés, email en minuscules...).
"""

import re
from datetime import date
from decimal import Decimal, InvalidOperation

from kampusbank.domaine.exceptions import (
    ChampObligatoireError,
    DateNaissanceInvalideError,
    EmailInvalideError,
    IbanInvalideError,
    MontantInvalideError,
    MotDePasseInvalideError,
    TelephoneInvalideError,
)
from kampusbank.domaine.iban import formater_iban

# Format d'email simple : texte@domaine.extension
MOTIF_EMAIL = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")

# Exactement 10 chiffres de 0 à 9
MOTIF_TELEPHONE = re.compile(r"^[0-9]{10}$")

# IBAN sans tirets ni espaces : FR76KPBK suivi de 19 chiffres
MOTIF_IBAN_COMPACT = re.compile(r"^FR76KPBK[0-9]{19}$")

LONGUEUR_MIN_MOT_DE_PASSE = 8
# bcrypt ne prend en compte que les 72 premiers octets d'un mot de passe
TAILLE_MAX_MOT_DE_PASSE = 72


def valider_texte_obligatoire(valeur: str, nom_champ: str) -> str:
    """Vérifie qu'un texte n'est pas vide et le renvoie sans espaces autour."""
    texte = valeur.strip()
    if texte == "":
        raise ChampObligatoireError(f"Le champ « {nom_champ} » est obligatoire.")
    return texte


def valider_email(email: str) -> str:
    """RG14 : vérifie le format de l'email et le renvoie en minuscules.

    L'unicité de l'email ne peut pas être vérifiée ici, car il faut consulter
    les utilisateurs déjà enregistrés : c'est le service d'inscription qui
    s'en charge.
    """
    email_propre = email.strip().lower()
    if not MOTIF_EMAIL.match(email_propre):
        raise EmailInvalideError(f"L'email « {email} » n'a pas un format valide.")
    return email_propre


def valider_telephone(telephone: str) -> str:
    """RG15 : vérifie que le téléphone contient exactement 10 chiffres.

    Les espaces sont acceptés à la saisie ("06 12 34 56 78") puis retirés.
    """
    telephone_propre = telephone.replace(" ", "")
    if not MOTIF_TELEPHONE.match(telephone_propre):
        raise TelephoneInvalideError("Le téléphone doit contenir exactement 10 chiffres.")
    return telephone_propre


def valider_iban(iban: str) -> str:
    """RG4 : vérifie le format d'un IBAN saisi et le renvoie au format officiel.

    On accepte une saisie en minuscules, avec ou sans tirets ou espaces :
    "fr76 kpbk 1234..." devient "FR76-KPBK-1234-...".
    """
    compact = iban.strip().upper().replace("-", "").replace(" ", "")
    if compact == "":
        raise IbanInvalideError("Saisissez l'IBAN du compte destinataire.")
    if not MOTIF_IBAN_COMPACT.match(compact):
        raise IbanInvalideError(
            f"L'IBAN « {iban} » n'a pas le format FR76-KPBK-XXXX-XXXX-XXXX-XXXX-XXX."
        )
    return formater_iban(compact[len("FR76KPBK") :])


def valider_mot_de_passe(mot_de_passe: str) -> str:
    """RG16 : au moins 8 caractères, dont 1 majuscule et 1 chiffre."""
    if len(mot_de_passe) < LONGUEUR_MIN_MOT_DE_PASSE:
        raise MotDePasseInvalideError(
            f"Le mot de passe doit contenir au moins {LONGUEUR_MIN_MOT_DE_PASSE} caractères."
        )
    if len(mot_de_passe.encode("utf-8")) > TAILLE_MAX_MOT_DE_PASSE:
        raise MotDePasseInvalideError("Le mot de passe est trop long.")
    if not any(caractere.isupper() for caractere in mot_de_passe):
        raise MotDePasseInvalideError("Le mot de passe doit contenir au moins une majuscule.")
    if not any(caractere.isdigit() for caractere in mot_de_passe):
        raise MotDePasseInvalideError("Le mot de passe doit contenir au moins un chiffre.")
    return mot_de_passe


def valider_date_naissance(date_naissance: date, aujourd_hui: date | None = None) -> date:
    """Vérifie que la date de naissance n'est pas dans le futur.

    Le paramètre ``aujourd_hui`` permet aux tests de fixer la date du jour.
    """
    if aujourd_hui is None:
        aujourd_hui = date.today()
    if date_naissance > aujourd_hui:
        raise DateNaissanceInvalideError("La date de naissance ne peut pas être dans le futur.")
    return date_naissance


def valider_montant(montant: str | int | Decimal) -> Decimal:
    """RG17 : vérifie qu'un montant est un nombre positif à 2 décimales au maximum.

    On accepte un texte (saisie de l'interface, avec point ou virgule, espaces
    entre les milliers autorisés), un entier
    ou un Decimal. Les float sont refusés : 0.1 + 0.2 ne vaut pas 0.3 en
    virgule flottante, ce qui est inacceptable pour de l'argent.

    Renvoie le montant sous forme de Decimal avec exactement 2 décimales.
    """
    # bool est un sous-type de int en Python : True vaudrait 1 €, on le refuse.
    if isinstance(montant, bool) or not isinstance(montant, (str, int, Decimal)):
        raise MontantInvalideError("Le montant doit être un nombre.")

    if isinstance(montant, str):
        # "1 000,50" -> "1000.50" : on retire les espaces (y compris insécables)
        # qui séparent les milliers, et la virgule devient un point.
        texte = "".join(montant.split()).replace("\u202f", "").replace(",", ".")
        if texte == "":
            raise MontantInvalideError("Saisissez un montant.")
        try:
            valeur = Decimal(texte)
        except InvalidOperation:
            raise MontantInvalideError(f"« {montant} » n'est pas un montant valide.") from None
    else:
        valeur = Decimal(montant)

    # Refuse les valeurs spéciales "NaN" et "Infinity"
    if not valeur.is_finite():
        raise MontantInvalideError("Le montant doit être un nombre fini.")
    if valeur <= 0:
        raise MontantInvalideError("Le montant doit être strictement positif.")
    # Arrondi à 2 décimales (impossible si le nombre est démesuré, ex : 1e40)
    try:
        arrondi = valeur.quantize(Decimal("0.01"))
    except InvalidOperation:
        raise MontantInvalideError("Le montant est trop grand.") from None
    # Plus de 2 chiffres après la virgule ? (ex : 10.555 devient 10.56, donc différent)
    if valeur != arrondi:
        raise MontantInvalideError("Le montant ne peut pas avoir plus de 2 décimales.")

    return arrondi
