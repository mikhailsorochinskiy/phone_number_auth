# backends.py
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.core.exceptions import MultipleObjectsReturned

User = get_user_model()


class PhoneAndPasswordBackend(ModelBackend):
    """Аутентификация по номеру телефона и паролю для админки"""

    def authenticate(self, request, phone_number=None, password=None, **kwargs):
        if phone_number is None or password is None:
            return None

        try:
            user = User.objects.get(phone_number=phone_number)

            # Проверяем пароль только для staff/superuser
            if user.is_staff or user.is_superuser:
                if user.check_password(password):
                    return user
            return None

        except User.DoesNotExist:
            return None
        except MultipleObjectsReturned:
            return None
