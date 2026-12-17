from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone

from accounts.models.custom_user_manager import CustomUserManager


class CustomUser(AbstractBaseUser, PermissionsMixin):
    """
    CUSTOM USER ATTRIBUTES
    - id: int - Primary key (auto-generated)
    - email: str - Login identifier (unique)
    - password: str - Hashed password (inherited from AbstractBaseUser)
    - first_name: str - First name (max 30 chars, optional)
    - last_name: str - Last name (max 30 chars, optional)
    - is_active: bool - Whether the account can log in
    - is_staff: bool - Whether the user can open the Django admin
    - is_superuser: bool - Whether the user has every permission (inherited from PermissionsMixin)
    - date_joined: datetime - When the account was created
    - last_login: datetime - Last successful login (inherited, optional)
    - ophthalmologist: ForeignKey - Linked Ophthalmologist record (optional)
    """

    FILLABLE = ['email', 'first_name', 'last_name', 'is_active', 'is_staff', 'is_superuser', 'ophthalmologist']

    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=30, blank=True)
    last_name = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    ophthalmologist = models.ForeignKey('clinic.Ophthalmologist', on_delete=models.CASCADE, blank=True, null=True)

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    def __str__(self) -> str:
        return self.email

    def get_full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    def get_short_name(self) -> str:
        return self.first_name

    def has_perm(self, perm: str, obj: object = None) -> bool:
        return self.is_superuser

    def has_module_perms(self, app_label: str) -> bool:
        return self.is_superuser

    def get_initial(self) -> str:
        return self.first_name[0]
