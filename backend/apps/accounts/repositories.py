from .models import OAuthIdentity, User


class UserRepository:
    def by_id(self, user_id):
        return User.objects.filter(pk=user_id, is_active=True).first()

    def by_email(self, email):
        return User.objects.filter(email=email.strip().lower()).first()

    def by_identity(self, provider, subject):
        identity = (
            OAuthIdentity.objects.select_related("user")
            .filter(provider=provider, subject=subject)
            .first()
        )
        return identity.user if identity else None

    def create(self, **fields):
        return User.objects.create_user(**fields)

    def add_identity(self, user, provider, subject):
        return OAuthIdentity.objects.create(user=user, provider=provider, subject=subject)

    def update(self, user, **fields):
        for name, value in fields.items():
            setattr(user, name, value)
        user.save(update_fields=list(fields))
        return user
