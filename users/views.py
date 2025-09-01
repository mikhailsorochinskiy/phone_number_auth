from core.models import User
from core.services import SMSSend
from django.views.generic import View
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib.auth import login
from django.core.exceptions import PermissionDenied


class SendCodeView(View):
    template_name = 'users/send_code.html'

    def get(self, request):
        return render(request, self.template_name)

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

        success, result = SMSSend.send_code(phone_number)

        if success:
            # Сохраняем номер в сессии для следующего шага
            request.session['login_phone'] = phone_number
            return redirect('users:verify_code')
        else:
            return render(request, self.template_name, {
                'error': f'Ошибка отправки SMS: {result}',
                'phone_number': phone_number
            })


class VerifyCodeView(View):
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

        is_valid, message = SMSSend.verify_code(phone_number, code)

        if is_valid:
            user, created = User.objects.get_or_create(phone_number=phone_number)

            # ЯВНО указываем бэкенд для логина
            user.backend = 'django.contrib.auth.backends.ModelBackend'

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


class LogoutView(View):
    def get(self, request):
        from django.contrib.auth import logout
        logout(request)
        return redirect('users:send_code')
