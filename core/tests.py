from django.test import TestCase
from django.core.exceptions import ValidationError
from core.models import User


class UserModelTest(TestCase):

    def setUp(self):
        self.user = User.objects.create(phone_number='+79991234567')

    def test_user_creation(self):
        """Тест создания пользователя"""
        self.assertEqual(self.user.phone_number, '+79991234567')
        self.assertTrue(self.user.user_invite_code)
        self.assertEqual(len(self.user.user_invite_code), 6)

    def test_invite_code_generation(self):
        """Тест генерации инвайт-кода"""
        invite_code = self.user.user_invite_code
        # Код должен содержать только буквы и цифры
        self.assertTrue(invite_code.isalnum())
        self.assertEqual(len(invite_code), 6)

    def test_activate_invite_code(self):
        """Тест активации инвайт-кода"""
        # Создаем второго пользователя для теста
        user2 = User.objects.create(phone_number='+79997654321')

        # Активируем инвайт-код первого пользователя
        user2.activate_invite_code(self.user.user_invite_code)

        self.assertEqual(user2.activated_invite_code, self.user.user_invite_code)

    def test_activate_own_invite_code(self):
        """Тест нельзя активировать свой инвайт-код"""
        with self.assertRaises(ValueError):
            self.user.activate_invite_code(self.user.user_invite_code)

    def test_activate_invalid_code(self):
        """Тест активации несуществующего кода"""
        with self.assertRaises(ValueError):
            self.user.activate_invite_code('INVALID')

    def test_get_referrals(self):
        """Тест получения рефералов"""
        # Создаем пользователей которые активировали код
        user2 = User.objects.create(phone_number='+79997654321')
        user3 = User.objects.create(phone_number='+79998887766')

        user2.activated_invite_code = self.user.user_invite_code
        user2.save()

        user3.activated_invite_code = self.user.user_invite_code
        user3.save()

        referrals = User.objects.filter(activated_invite_code=self.user.user_invite_code)
        self.assertEqual(referrals.count(), 2)
        self.assertIn(user2, referrals)
        self.assertIn(user3, referrals)
