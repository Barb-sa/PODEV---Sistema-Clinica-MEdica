from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User
from django.db.models import Q


class EmailOuUsernameBackend(ModelBackend):
    """Autentica um User do Django usando tanto o username quanto o email."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        identificador = (username or kwargs.get("email") or "").strip()
        if not identificador or not password:
            return None

        user = (
            User.objects.filter(
                Q(username__iexact=identificador) | Q(email__iexact=identificador)
            )
            .order_by("id")
            .first()
        )

        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None