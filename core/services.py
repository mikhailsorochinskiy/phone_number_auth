import requests
from django.conf import settings
import string
import random
from django.core.cache import cache
from django.utils import timezone
from datetime import timedelta


class SMSSend:

    @staticmethod
    def send_code(phone_number):
        characters = string.digits
        code = ''.join(random.choice(characters) for _ in range(4))
        message = f'Ваш код для входа в ReferralSystem: {code}'

        # Сохраняем в кеш на 10 минут
        cache_key = f'verification_code_{phone_number}'
        cache.set(cache_key, {
            'code': code,
            'created_at': timezone.now().isoformat(),
            'attempts': 0
        }, settings.VERIFICATION_CODE_EXPIRE_MINUTES * 60)

        try:
            response = requests.post(
                settings.SMSAERO_URL,
                auth=(settings.SMSAERO_EMAIL, settings.SMSAERO_API_KEY),
                json={
                    "number": phone_number,
                    "text": message,
                    "sign": "SMS Aero",  # Подпись отправителя
                    "channel": "DIRECT"  # Канал отправки
                }
            )

            if response.status_code == 200:
                return True, code
            else:
                # Логируем ошибку
                print(f"SMS sending failed: {response.status_code} - {response.text}")
                return False, "Ошибка отправки SMS"

        except Exception as e:
            print(f"SMS sending error: {e}")
            return False, str(e)

    @staticmethod
    def verify_code(phone_number, code):
        """Проверяет код верификации"""
        cache_key = f'verification_code_{phone_number}'
        cached_data = cache.get(cache_key)

        if not cached_data:
            return False, "Код не найден или истек"

        # Проверяем количество попыток
        if cached_data['attempts'] >= 3:
            cache.delete(cache_key)
            return False, "Превышено количество попыток"

        # Увеличиваем счетчик попыток
        cached_data['attempts'] += 1
        cache.set(cache_key, cached_data, settings.VERIFICATION_CODE_EXPIRE_MINUTES * 60)

        if cached_data['code'] == code:
            # Код верный, удаляем из кеша
            cache.delete(cache_key)
            return True, "Код верный"

        return False, "Неверный код"
