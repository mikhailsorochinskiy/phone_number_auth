import random
import string
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator


class User(AbstractUser):
    password = models.CharField(
        max_length=128,
        blank=True,
        null=True,
        verbose_name="Пароль (для админки)"
    )
    username = models.CharField(max_length=150, blank=True, null=True)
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
        blank=True,
        null=True,
        verbose_name="Активированный инвайт-код"
    )

    USERNAME_FIELD = 'phone_number'
    REQUIRED_FIELDS = ['username']

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return f"{self.phone_number}"

    def save(self, *args, **kwargs):
        # Генерируем инвайт-код только при создании пользователя
        if not self.user_invite_code:
            self.user_invite_code = self.generate_invite_code()
        super().save(*args, **kwargs)

    def generate_invite_code(self):
        """Генерация случайного 6-значного инвайт-кода из цифр и букв"""
        characters = string.ascii_uppercase + string.digits
        while True:
            code = ''.join(random.choice(characters) for _ in range(6))
            # Проверяем уникальность кода
            if not User.objects.filter(user_invite_code=code).exists():
                return code

    def can_activate_invite_code(self):
        """Проверяет, может ли пользователь активировать инвайт-код"""
        return not self.activated_invite_code

    def activate_invite_code(self, code_to_activate):
        """Активирует инвайт-код с проверками"""
        if not self.can_activate_invite_code():
            raise ValueError("Вы уже активировали инвайт-код")

        if code_to_activate == self.user_invite_code:
            raise ValueError("Нельзя активировать собственный инвайт-код")

        # Проверяем существование кода в системе
        if not User.objects.filter(user_invite_code=code_to_activate).exists():
            raise ValueError("Инвайт-код не найден")

        self.activated_invite_code = code_to_activate
        self.save()
        return True
