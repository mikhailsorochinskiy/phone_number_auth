from rest_framework import serializers
from .models import User
from django.core.validators import RegexValidator
from .services import SMSSend


class PhoneNumberSerializer(serializers.Serializer):
    phone_number = serializers.CharField(
        max_length=15,
        validators=[
            RegexValidator(
                regex=r'^\+?1?\d{9,15}$',
                message="Номер телефона должен быть в формате: '+79991234567'."
            )
        ]
    )

    def validate_phone_number(self, value):
        if value.startswith('8'):
            value = '+7' + value[1:]
        elif value.startswith('7'):
            value = '+' + value
        elif not value.startswith('+'):
            value = '+7' + value
        return value


class VerifyCodeSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=15)
    code = serializers.CharField(max_length=4, min_length=4)

    def validate(self, data):
        phone_number = data['phone_number']
        code = data['code']

        is_valid, message = SMSSend.verify_code(phone_number, code)

        if not is_valid:
            raise serializers.ValidationError({"code": message})

        return data


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)
    activate_invite = serializers.CharField(
        write_only=True,
        required=False,
        max_length=6,
        allow_blank=True
    )
    referals = serializers.SerializerMethodField()

    def get_referals(self, obj):
        referals = User.objects.filter(activated_invite_code=obj.user_invite_code)
        return [ref.phone_number for ref in referals]

    class Meta:
        model = User
        fields = ('id',
                  'phone_number',
                  'user_invite_code',
                  'password',
                  'activated_invite_code',
                  'activate_invite',
                  'verification_code',
                  'referals')
        read_only_fields = (
            'id',
            'user_invite_code',
            'activated_invite_code'
        )

    def validate_activate_invite(self, value):
        """Валидация инвайт-кода"""
        if not value:
            return value

        value = value.upper().strip()

        if len(value) != 6:
            raise serializers.ValidationError("Инвайт-код должен содержать 6 символов")

        return value

    def update(self, instance, validated_data):
        # Обработка активации инвайт-кода
        invite_code_to_activate = validated_data.pop('activate_invite', None)

        if invite_code_to_activate:
            try:
                instance.activate_invite_code(invite_code_to_activate)
            except ValueError as e:
                raise serializers.ValidationError({"activate_invite": str(e)})

        # Обновление пароля
        password = validated_data.pop('password', None)
        if password:
            instance.set_password(password)
            instance.save()

        return super().update(instance, validated_data)
