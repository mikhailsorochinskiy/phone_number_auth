# api/tests/test_api.py
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.urls import reverse
from core.models import User
from django.core.cache import cache
from unittest.mock import patch, MagicMock


class AuthAPITest(APITestCase):

    def setUp(self):
        self.client = APIClient()
        self.request_code_url = reverse('api:request_auth_code')
        self.verify_code_url = reverse('api:verify_auth_code')
        cache.clear()

    @patch('api.views.SMSSend.send_code')
    def test_request_code_success(self, mock_send_code):
        """Тест успешного запроса SMS кода"""
        # Настраиваем мок
        mock_send_code.return_value = (True, '1234')

        data = {'phone_number': '+79991234567'}
        response = self.client.post(self.request_code_url, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'success')
        self.assertEqual(response.data['message'], 'Код отправлен на ваш телефон')

    @patch('api.views.SMSSend.send_code')
    def test_request_code_service_error(self, mock_send_code):
        """Тест ошибки при отправке SMS"""
        mock_send_code.return_value = (False, 'Ошибка сервиса SMS')

        data = {'phone_number': '+79991234567'}
        response = self.client.post(self.request_code_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data['status'], 'error')
        self.assertEqual(response.data['message'], 'Ошибка сервиса SMS')

    @patch('api.views.SMSSend.verify_code')
    def test_verify_code_success_new_user(self, mock_verify_code):
        """Тест успешной верификации кода для нового пользователя"""
        # Настраиваем мок для успешной проверки
        mock_verify_code.return_value = (True, 'Код верный')

        data = {'phone_number': '+79991234567', 'code': '1234'}
        response = self.client.post(self.verify_code_url, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'success')
        self.assertTrue(response.data['is_new_user'])
        self.assertIn('tokens', response.data)

        # Проверяем что пользователь создан
        user_exists = User.objects.filter(phone_number='+79991234567').exists()
        self.assertTrue(user_exists)

    @patch('api.views.SMSSend.verify_code')
    def test_verify_code_success_existing_user(self, mock_verify_code):
        """Тест успешной верификации для существующего пользователя"""
        mock_verify_code.return_value = (True, 'Код верный')

        # Создаем пользователя заранее
        User.objects.create(phone_number='+79991234567')

        data = {'phone_number': '+79991234567', 'code': '1234'}
        response = self.client.post(self.verify_code_url, data)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'success')
        self.assertFalse(response.data['is_new_user'])

    @patch('api.views.SMSSend.verify_code')
    def test_verify_code_invalid_code(self, mock_verify_code):
        """Тест верификации неверного кода"""
        mock_verify_code.return_value = (False, 'Неверный код')

        data = {'phone_number': '+79991234567', 'code': '0000'}
        response = self.client.post(self.verify_code_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(str(response.data['code'][0]), 'Неверный код')

    @patch('api.views.SMSSend.verify_code')
    def test_verify_code_service_error(self, mock_verify_code):
        """Тест ошибки сервиса при верификации"""
        mock_verify_code.return_value = (False, 'Ошибка сервиса')

        data = {'phone_number': '+79991234567', 'code': '1234'}
        response = self.client.post(self.verify_code_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(str(response.data['code'][0]), 'Ошибка сервиса')

    def test_verify_code_serializer_invalid_phone(self):
        """Тест невалидного номера телефона"""
        data = {'phone_number': 'invalid', 'code': '1234'}
        response = self.client.post(self.verify_code_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_verify_code_serializer_invalid_code(self):
        """Тест невалидного кода"""
        data = {'phone_number': '+79991234567', 'code': '12'}  # Слишком короткий код
        response = self.client.post(self.verify_code_url, data)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('code', response.data)


class UserViewSetTest(APITestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(phone_number='+79991234567')
        self.client.force_authenticate(user=self.user)
        self.list_url = reverse('api:users-list')

    def test_create_user_not_allowed(self):
        """Тест что создание пользователя через API запрещено"""
        data = {'phone_number': '+79998887766'}
        response = self.client.post(self.list_url, data)

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(response.data['detail'], 'Используйте SMS-авторизацию для регистрации')

    def test_get_user_list_as_admin(self):
        """Тест получения списка пользователей админом"""
        admin = User.objects.create(phone_number='+79998887766', is_staff=True)
        self.client.force_authenticate(user=admin)

        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_user_list_as_regular_user(self):
        """Тест что обычный пользователь видит только себя"""
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_get_user_detail(self):
        """Тест получения деталей пользователя"""
        detail_url = reverse('api:users-detail', kwargs={'pk': self.user.pk})
        response = self.client.get(detail_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['phone_number'], self.user.phone_number)

    def test_update_user_profile(self):
        """Тест обновления профиля"""
        detail_url = reverse('api:users-detail', kwargs={'pk': self.user.pk})
        data = {'activated_invite_code': 'TEST12'}

        response = self.client.patch(detail_url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
