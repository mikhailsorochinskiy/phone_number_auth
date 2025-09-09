from rest_framework import viewsets, status, views
from .serializers import UserSerializer, PhoneNumberSerializer, VerifyCodeSerializer
from core.models import User
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from core.services import SMSSend
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken


class RequestAuthCodeView(views.APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PhoneNumberSerializer(data=request.data)

        if serializer.is_valid():
            phone_number = serializer.validated_data['phone_number']

            success, result = SMSSend.send_code(phone_number)

            if success:
                return Response({
                    "status": "success",
                    "message": "Код отправлен на ваш телефон",
                    "code": result  # Для разработки
                })
            else:
                return Response({
                    "status": "error",
                    "message": result
                }, status=status.HTTP_400_BAD_REQUEST)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class VerifyAuthCodeView(views.APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyCodeSerializer(data=request.data)

        if serializer.is_valid():
            phone_number = serializer.validated_data['phone_number']
            code = serializer.validated_data['code']

            is_valid, message = SMSSend.verify_code(phone_number, code)

            if not is_valid:
                return Response({
                    "status": "error",
                    "message": message
                }, status=status.HTTP_400_BAD_REQUEST)

            # Находим или создаем пользователя только если код верный
            user, created = User.objects.get_or_create(phone_number=phone_number)

            # Генерируем JWT токены
            refresh = RefreshToken.for_user(user)

            return Response({
                "status": "success",
                "message": "Аутентификация успешна",
                "user_id": user.id,
                "phone_number": user.phone_number,
                "tokens": {
                    "refresh": str(refresh),
                    "access": str(refresh.access_token),
                },
                "is_new_user": created
            })

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserViewSet(viewsets.ModelViewSet):
    serializer_class = UserSerializer
    queryset = User.objects.all()

    def get_permissions(self):
        if self.action in ['create']:
            return [AllowAny()]
        if self.action in ['list']:
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return User.objects.all()
        return User.objects.filter(pk=user.pk)

    def create(self, request, *args, **kwargs):
        return Response(
            {"detail": "Используйте SMS-авторизацию для регистрации"},
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )
