from django.test import TestCase, Client
from django.urls import reverse
from core.models import User
from django.core.cache import cache
from unittest.mock import patch
from users.test.mock import MockSMSService, MockSMSServiceError


class WebViewsTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create(phone_number='+79991234567')
        cache.clear()

    @patch('users.views.SMSSend', MockSMSService)
    def test_send_code_page_get(self):
        """Тест GET запроса страницы отправки кода"""
        response = self.client.get(reverse('users:send_code'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'users/send_code.html')
        self.assertContains(response, 'Вход по SMS')

    @patch('users.views.SMSSend', MockSMSService)
    def test_send_code_page_post_success(self):
        """Тест успешного POST запроса отправки кода"""
        data = {'phone_number': '+79998887766'}
        response = self.client.post(reverse('users:send_code'), data)

        self.assertEqual(response.status_code, 302)  # Редирект на verify_code
        self.assertIn('login_phone', self.client.session)
        self.assertEqual(self.client.session['login_phone'], '+79998887766')

    @patch('users.views.SMSSend', MockSMSServiceError)
    def test_send_code_page_post_error(self):
        """Тест POST запроса с ошибкой отправки"""
        data = {'phone_number': '+79998887766'}
        response = self.client.post(reverse('users:send_code'), data)

        self.assertEqual(response.status_code, 200)  # Остается на странице
        self.assertContains(response, 'Ошибка отправки SMS')

    def test_send_code_page_post_invalid(self):
        """Тест POST запроса с невалидными данными"""
        data = {'phone_number': ''}  # Пустой номер
        response = self.client.post(reverse('users:send_code'), data)

        self.assertEqual(response.status_code, 200)

    @patch('users.views.SMSSend', MockSMSService)
    def test_verify_code_page_get_with_session(self):
        """Тест GET запроса страницы верификации с сессией"""
        # Устанавливаем номер в сессии
        session = self.client.session
        session['login_phone'] = '+79991234567'
        session.save()

        response = self.client.get(reverse('users:verify_code'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'users/verify_code.html')
        self.assertContains(response, '+79991234567')

    def test_verify_code_page_get_without_session(self):
        """Тест GET запроса без сессии - редирект"""
        response = self.client.get(reverse('users:verify_code'))

        self.assertEqual(response.status_code, 302)  # Редирект на send_code
        self.assertEqual(response.url, reverse('users:send_code'))

    @patch('users.views.SMSSend', MockSMSService)
    def test_verify_code_page_post_success(self):
        """Тест успешного POST запроса верификации"""
        # Устанавливаем сессию
        session = self.client.session
        session['login_phone'] = '+79991234567'
        session.save()

        data = {'code': '1234'}
        response = self.client.post(reverse('users:verify_code'), data)

        self.assertEqual(response.status_code, 302)  # Редирект на профиль
        self.assertEqual(response.url, reverse('users:profile'))

        # Проверяем что пользователь аутентифицирован
        response_profile = self.client.get(reverse('users:profile'))
        self.assertEqual(response_profile.status_code, 200)

    @patch('users.views.SMSSend', MockSMSServiceError)
    def test_verify_code_page_post_error(self):
        """Тест POST запроса с ошибкой верификации"""
        session = self.client.session
        session['login_phone'] = '+79991234567'
        session.save()

        data = {'code': '0000'}
        response = self.client.post(reverse('users:verify_code'), data)

        self.assertEqual(response.status_code, 200)  # Остается на странице

    def test_verify_code_page_post_no_code(self):
        """Тест POST запроса без кода"""
        session = self.client.session
        session['login_phone'] = '+79991234567'
        session.save()

        data = {'code': ''}  # Пустой код
        response = self.client.post(reverse('users:verify_code'), data)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Введите код подтверждения')

    def test_profile_page_authenticated(self):
        """Тест страницы профиля для аутентифицированного пользователя"""
        self.client.force_login(self.user)
        response = self.client.get(reverse('users:profile'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'users/profile.html')
        self.assertContains(response, self.user.phone_number)
        self.assertContains(response, self.user.user_invite_code)

    def test_profile_page_unauthenticated(self):
        """Тест редиректа для неаутентифицированного пользователя"""
        response = self.client.get(reverse('users:profile'))

        self.assertEqual(response.status_code, 302)  # Редирект на send_code
        self.assertEqual(response.url, reverse('users:send_code'))

    @patch('users.views.SMSSend', MockSMSService)
    def test_profile_page_post_activate_invite(self):
        """Тест активации инвайт-кода в профиле"""
        self.client.force_login(self.user)

        # Создаем второго пользователя для инвайт-кода
        user2 = User.objects.create(phone_number='+79997654321')

        data = {'invite_code': user2.user_invite_code}
        response = self.client.post(reverse('users:profile'), data)

        self.assertEqual(response.status_code, 302)  # Редирект на себя
        self.assertEqual(response.url, reverse('users:profile'))

        # Проверяем что код активирован
        self.user.refresh_from_db()
        self.assertEqual(self.user.activated_invite_code, user2.user_invite_code)

    def test_profile_page_post_activate_own_invite(self):
        """Тест попытки активации собственного инвайт-кода"""
        self.client.force_login(self.user)

        data = {'invite_code': self.user.user_invite_code}
        response = self.client.post(reverse('users:profile'), data)

        self.assertEqual(response.status_code, 302)
        # Должно быть сообщение об ошибке через messages framework

    def test_logout(self):
        """Тест выхода из системы"""
        self.client.force_login(self.user)
        response = self.client.get(reverse('users:logout'))

        self.assertEqual(response.status_code, 302)  # Редирект на send_code
        self.assertEqual(response.url, reverse('users:send_code'))

        # Проверяем что пользователь разлогинен
        response_profile = self.client.get(reverse('users:profile'))
        self.assertEqual(response_profile.status_code, 302)
