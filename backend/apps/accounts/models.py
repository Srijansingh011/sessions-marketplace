from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, email, name, **extra):
        user = self.model(email=email.strip().lower(), name=name, **extra)
        user.set_unusable_password()  # Sign-in is OAuth only.
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    class Role(models.TextChoices):
        USER = "user", "User"
        CREATOR = "creator", "Creator"

    class Interest(models.TextChoices):
        MEDITATION = "meditation", "Meditation"
        YOGA = "yoga", "Yoga"
        STRESS = "stress", "Stress management"
        SLEEP = "sleep", "Better sleep"
        MENTAL_WELLNESS = "mental_wellness", "Mental wellness"
        SPIRITUAL = "spiritual", "Spiritual growth"
        FITNESS = "fitness", "Fitness"

    email = models.EmailField(unique=True)
    name = models.CharField(max_length=120)
    bio = models.CharField(max_length=500, blank=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.USER)
    avatar_key = models.CharField(max_length=200, blank=True)  # uploaded by the user
    provider_avatar_url = models.URLField(max_length=500, blank=True)  # fallback from OAuth
    # Interest values. Null means never asked; an empty list means they skipped.
    interests = models.JSONField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD = "email"
    objects = UserManager()

    @property
    def is_creator(self):
        return self.role == self.Role.CREATOR


class OAuthIdentity(models.Model):
    """One external login. A user may have both a Google and a GitHub identity."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="identities")
    provider = models.CharField(max_length=20)
    subject = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["provider", "subject"], name="unique_oauth_identity")
        ]
