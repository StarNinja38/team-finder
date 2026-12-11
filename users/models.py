import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

from .avatars import make_avatar


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("Нужно указать email")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self._create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("email", unique=True)
    name = models.CharField("имя", max_length=124)
    surname = models.CharField("фамилия", max_length=124)
    avatar = models.ImageField("аватар", upload_to="avatars/")
    # при регистрации телефона нет, поэтому в базе может быть пустым,
    # а в форме профиля он обязательный
    phone = models.CharField("телефон", max_length=12, blank=True)
    github_url = models.URLField("ссылка на GitHub", blank=True)
    about = models.TextField("о себе", max_length=256, blank=True)
    is_active = models.BooleanField("активный", default=True)
    is_staff = models.BooleanField("администратор", default=False)
    date_joined = models.DateTimeField("дата регистрации", auto_now_add=True)
    favorites = models.ManyToManyField(
        "projects.Project",
        verbose_name="избранные проекты",
        related_name="interested_users",
        blank=True,
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"
        ordering = ("-id",)

    def __str__(self):
        return f"{self.name} {self.surname}"

    def save(self, *args, **kwargs):
        if not self.avatar:
            self.avatar.save(f"avatar_{uuid.uuid4()}.png", make_avatar(self.name), save=False)
        super().save(*args, **kwargs)
