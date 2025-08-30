from rest_framework import viewsets, status, views
from .serializers import UserSerializer, PhoneNumberSerializer, VerifyCodeSerializer
from .models import User
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from .services import SMSSend
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.views.generic import View, DetailView
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib.auth import login
from django.core.exceptions import PermissionDenied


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

            # Находим или создаем пользователя (автоматическая регистрация)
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

# Шаблоны для html-форм
class SendCode(View):
    template_name = 'users/send_code.html'

    def post(self, request):
        phone_number = request.POST.get('phone_number')

        if not phone_number:
            render(request, self.template_name, {'error': 'Введите номер телефона'})

        if phone_number.startswith('8'):
            phone_number = '+7' + phone_number[1:]
        elif phone_number.startswith('7'):
            phone_number = '+' + phone_number
        elif not phone_number.startswith('+'):
            phone_number = '+7' + phone_number

        import string
        import random
        characters = string.digits
        code = ''.join(random.choice(characters) for _ in range(4))
        print(f'код: {code}')
        request.session['login_phone'] = phone_number
        request.session['code'] = code
        return redirect('users:verify_code')


class VerifyCode(View):
    template_name = 'users/verify_code.html'

    def get(self, request):
        phone_number = request.session.get('login_phone')
        if not phone_number:
            return redirect('users:send_code')

        return render(request, self.template_name, {
            'phone_number': phone_number
        })

    def post(self, request):
        phone_number = request.session.get('login_phone')
        code = request.POST.get('code')

        if not phone_number:
            return redirect('users:send_code')

        if not code:
            return render(request, self.template_name, {
                'error': 'Введите код подтверждения',
                'phone_number': phone_number
            })

        if code == request.session.get('code'):
            user, created = User.objects.get_or_create(phone_number=phone_number)

            # Логиним пользователя (создаем сессию)
            login(request, user)

            # Очищаем сессию
            if 'login_phone' in request.session:
                del request.session['login_phone']

            return redirect('users:profile')
        else:
            return render(request, self.template_name, {
                'error': "ошибка",
                'phone_number': phone_number
            })


class ProfileView(View):
    template_name = 'users/profile.html'

    def get(self, request):
        if not request.user.is_authenticated:
            return redirect('users:send_code')

        user = request.user
        referrals = User.objects.filter(activated_invite_code=user.user_invite_code)

        return render(request, self.template_name, {
            'user': user,
            'referrals': referrals
        })

    def post(self, request):
        if not request.user.is_authenticated:
            return redirect('users:send_code')

        user = request.user
        invite_code = request.POST.get('invite_code', '').upper().strip()

        if invite_code:
            try:
                user.activate_invite_code(invite_code)
                # Сообщение об успехе можно передать через messages framework
                from django.contrib import messages
                messages.success(request, f'Инвайт-код {invite_code} активирован!')
            except ValueError as e:
                from django.contrib import messages
                messages.error(request, str(e))

        return redirect('users:profile')
