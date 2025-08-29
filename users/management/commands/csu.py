from django.core.management.base import BaseCommand

from users.models import User


class Command(BaseCommand):
    def handle(self, *args, **options):
        user, created = User.objects.get_or_create(
            phone_number="+79991112233",
            defaults={
                'is_staff': True,
                'is_superuser': True,
                'is_active': True
            }
        )
        if created:
            user.set_password('admin')
            user.is_active = True
            user.is_staff = True
            user.is_superuser = True
            user.save()
            self.stdout.write(self.style.SUCCESS(
                'Суперпользователь создан!'
            ))
        else:
            self.stdout.write(self.style.WARNING(
                'Суперпользователь уже существует!'
            ))
