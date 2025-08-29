from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, RequestAuthCodeView, VerifyAuthCodeView


app_name = 'users'

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='users')

urlpatterns = [
    path('auth/request-code/', RequestAuthCodeView.as_view(), name='request_auth_code'),
    path('auth/verify-code/', VerifyAuthCodeView.as_view(), name='verify_auth_code'),
] + router.urls
