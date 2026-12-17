from typing import TYPE_CHECKING

from django.contrib.auth.models import BaseUserManager

if TYPE_CHECKING:  # import only for type hints: CustomUser imports this module
    from accounts.models.custom_user import CustomUser


class CustomUserManager(BaseUserManager):
    """Creates users identified by email instead of a username."""

    def create_user(self, email: str, password: str | None = None, first_name: str = "",
                    last_name: str = "", **extra_fields) -> "CustomUser":
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, first_name=first_name, last_name=last_name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str | None = None, first_name: str = "",
                         last_name: str = "", **extra_fields) -> "CustomUser":
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, first_name, last_name, **extra_fields)
