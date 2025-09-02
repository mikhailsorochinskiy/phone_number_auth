from unittest.mock import Mock


class MockSMSSend:
    """Мок-класс для имитации отправки и проверки SMS кодов"""

    @staticmethod
    def send_code(phone_number):
        """
        Имитирует отправку SMS кода.
        Всегда возвращает успех и код '1234' для тестов.
        """
        # В реальности здесь бы сохранялся код в кеш
        return True, '1234'

    @staticmethod
    def verify_code(phone_number, code):
        """
        Имитирует проверку SMS кода.
        Принимает только код '1234', остальные отклоняет.
        """
        if code == '1234':
            return True, 'Код верный'
        return False, 'Неверный код'


class MockSMSSendError:
    """Мок-класс для имитации ошибок SMS сервиса"""

    @staticmethod
    def send_code(phone_number):
        """Всегда возвращает ошибку"""
        return False, 'Ошибка сервиса SMS'

    @staticmethod
    def verify_code(phone_number, code):
        """Всегда возвращает ошибку проверки"""
        return False, 'Неверный код'
