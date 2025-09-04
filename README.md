# Referral System API

Система аутентификации по SMS с реферальной программой. Проект имеет как и RESTAPI, так и веб-интерфейс.

## Быстрый старт
Предварительно нужно зарегистрироваться в сервисе https://smsaero.ru/integration/api/ для отправки смс-кодов.
### Установка
```bash
git clone https://github.com/mikhailsorochinskiy/phone_number_auth.git
cd phone_number_auth
pip install poetry
poetry install
```
## Настройка окружения
Создайте файл .env:
POSTGRES_DB=
POSTGRES_USER=
POSTGRES_PASSWORD=
POSTGRES_PORT=
POSTGRES_HOST=
SECRET_KEY=
DEBUG=True
SMSAERO_EMAIL=
SMSAERO_API_KEY=
REDIS_URL=

## Запуск
```bash
python manage.py migrate
python manage.py runserver
```

## API Endpoints
### Аутентификация
1. Запрос SMS кода
POST /api/auth/request-code/
```json
{
    "phone_number": "+79991234567"
}
```
Ответ:
```json
{
    "status": "success",
    "message": "Код отправлен на ваш телефон",
    "code": "1234"
}
```
2. Верификация кода
POST /api/auth/verify-code/
Тело запроса:
```json
{
    "phone_number": "+79991234567",
    "code": "1234"
}
```
Ответ:
```json
{
    "status": "success",
    "message": "Аутентификация успешна",
    "user_id": 1,
    "phone_number": "+79991234567",
    "tokens": {
        "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
    },
    "is_new_user": true
}
```
### Пользователи
3. Получить профиль
GET /api/users/{id}/
Заголовки:
```text
Authorization: Bearer <access_token>
```
Ответ:
```json
{
    "id": 1,
    "phone_number": "+79991234567",
    "user_invite_code": "ABC123",
    "activated_invite_code": "",
    "activation_date": "2024-01-01T12:00:00Z",
    "referrals": []
}
```
4. Активировать инвайт-код
Активировать чужой код можно только 1 раз и при наличии его в системе, поэтому нужно создать 2 пользователей.
PATCH /api/users/{id}/
Заголовки:
```text
Authorization: Bearer <access_token>
Тело запроса:
```
```json
{
    "activate_invite": "DEF456"
}
```
Ответ:
```json
{
    "id": 1,
    "phone_number": "+79991234567",
    "user_invite_code": "ABC123",
    "activated_invite_code": "DEF456",
    "activation_date": "2024-01-01T12:00:00Z",
    "referrals": []
}
```

## Развертывание с Docker
### Запуск с Docker Compose
```bash
docker-compose up --build
```
### Создание суперпользователя
```bash
docker-compose exec web python manage.py csu
```

## Технологии
Backend: Django 5.2.5, Django REST Framework
База данных: PostgreSQL
Кеширование: Redis
Аутентификация: JWT Tokens
SMS: SMS Aero API
Контейнеризация: Docker, Docker Compose

## Запуск тестов
````commandline
python manage.py test
````

## API Documentation

После запуска контейнера документация будет доступна по адресам:

Swagger UI: http://localhost:8000/swagger/
Redoc UI: http://localhost:8000/redoc/