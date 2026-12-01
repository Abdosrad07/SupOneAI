"""
Endpoints d'authentification pour l'application mobile.

- POST /api/auth/register/ : création de compte (retourne le token DRF)
- POST /api/auth/login/    : connexion (retourne le token DRF)
- POST /api/auth/logout/   : suppression du token (authentifié)
- GET  /api/auth/me/       : profil de l'utilisateur courant (authentifié)
- PATCH /api/auth/me/      : mise à jour du nom et de l'email (authentifié)

Les tokens reposent sur rest_framework.authtoken (déjà installé et migré).
Throttling : 30 req/h sur login et register pour freiner le brute-force.
"""

from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from users.models import CustomUser

AUTH_THROTTLE_RATE = "30/hour"


class AuthRateThrottle(ScopedRateThrottle):
    throttle_scope = "auth"


def _user_payload(user) -> dict:
    return {"id": user.id, "username": user.username, "email": user.email}


def _token_payload(user) -> dict:
    token, _ = Token.objects.get_or_create(user=user)
    return {"token": token.key, "user": _user_payload(user)}


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthRateThrottle])
def register(request):
    """Création de compte : {username, email?, password} → {token, user}."""
    username = (request.data.get("username") or "").strip()
    email = (request.data.get("email") or "").strip()
    password = request.data.get("password") or ""

    errors = {}
    if not username or len(username) < 3:
        errors["username"] = "3 caractères minimum."
    elif CustomUser.objects.filter(username__iexact=username).exists():
        errors["username"] = "Ce nom est déjà pris."
    if email and "@" not in email:
        errors["email"] = "Email invalide."
    if len(password) < 6:
        errors["password"] = "6 caractères minimum."
    if errors:
        return Response(errors, status=status.HTTP_400_BAD_REQUEST)

    user = CustomUser.objects.create_user(
        username=username, email=email or "", password=password
    )
    return Response(_token_payload(user), status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthRateThrottle])
def login(request):
    """Connexion : {username (ou email), password} → {token, user}."""
    identifier = (request.data.get("username") or "").strip()
    password = request.data.get("password") or ""

    if not identifier or not password:
        return Response(
            {"detail": "Identifiants requis."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Permet la connexion par email ou par nom d'utilisateur
    if "@" in identifier:
        target = CustomUser.objects.filter(email__iexact=identifier).first()
        if target:
            identifier = target.username

    user = authenticate(request, username=identifier, password=password)
    if user is None:
        return Response(
            {"detail": "Identifiants incorrects."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    return Response(_token_payload(user))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    """Supprime le token courant (déconnexion de l'appareil)."""
    Token.objects.filter(user=request.user).delete()
    return Response({"detail": "Déconnecté."})


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def me(request):
    """Profil courant : lecture (validation du token) et mise à jour."""
    user = request.user

    if request.method == "PATCH":
        username = (request.data.get("username") or "").strip()
        email = (request.data.get("email") or "").strip()

        errors = {}
        if len(username) < 3:
            errors["username"] = "3 caractères minimum."
        elif len(username) > 60:
            errors["username"] = "60 caractères maximum."
        elif (
            CustomUser.objects.filter(username__iexact=username)
            .exclude(pk=user.pk)
            .exists()
        ):
            errors["username"] = "Ce nom est déjà pris."

        if email:
            try:
                validate_email(email)
            except ValidationError:
                errors["email"] = "Email invalide."

        if errors:
            return Response(errors, status=status.HTTP_400_BAD_REQUEST)

        user.username = username
        user.email = email
        user.save(update_fields=["username", "email"])

    return Response(_user_payload(user))
