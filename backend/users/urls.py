"""
Routing de l'app users.

- /api/auth/ : endpoints d'authentification (register, login, logout, me)
"""

from django.urls import path

from users.auth_views import login, logout, me, register

urlpatterns = [
    path("auth/register/", register, name="auth-register"),
    path("auth/login/", login, name="auth-login"),
    path("auth/logout/", logout, name="auth-logout"),
    path("auth/me/", me, name="auth-me"),
]
