from unittest.mock import Mock


class MockSMSService:
    """Мок-сервис для веб-тестов"""

    @staticmethod
    def send_code(phone_number):
        """Имитация отправки SMS кода"""
        return True, '1234'

    @staticmethod
    def verify_code(phone_number, code):
        """Имитация проверки кода"""
        if code == '1234':
            return True, 'Код верный'
        return False, 'Неверный код'


class MockSMSServiceError:
    """Мок-сервис с ошибками для веб-тестов"""

    @staticmethod
    def send_code(phone_number):
        """Имитация ошибки отправки"""
        return False, 'Ошибка отправки SMS'

    @staticmethod
    def verify_code(phone_number, code):
        """Имитация ошибки проверки"""
        return False, 'Неверный код'
