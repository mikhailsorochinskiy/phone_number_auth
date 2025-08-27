import random
import string
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator


class User(AbstractUser):
    username = None
    phone_number = models.CharField(
        max_length=15,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^\+?1?\d{9,15}$',
                message="Номер телефона должен быть в формате: '+79991234567'."
            )
        ],
        verbose_name="Номер телефона"
    )

    user_invite_code = models.CharField(
        max_length=6,
        unique=True,
        blank=True,
        verbose_name="Инвайт-код пользователя"
    )

    activated_invite_code = models.CharField(
        max_length=6,
        unique=True,
        blank=True,
        verbose_name="Активированный инвайт-код"
    )

    verification_code = models.CharField(
        max_length=4,
        blank=True,
        verbose_name="Код верификации"
    )

    USERNAME_FIELD = 'phone_number'
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return f"{self.phone_number}"

    def save(self, *args, **kwargs):
        # Генерируем инвайт-код только при создании пользователя
        if not self.user_invite_code:
            self.invite_code = self.generate_invite_code()
        super().save(*args, **kwargs)

    def generate_invite_code(self):
        """Генерация случайного 6-значного инвайт-кода из цифр и букв"""
        characters = string.ascii_uppercase + string.digits
        while True:
            code = ''.join(random.choice(characters) for _ in range(6))
            # Проверяем уникальность кода
            if not User.objects.filter(user_invite_code=code).exists():
                return code

