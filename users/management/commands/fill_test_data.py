from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from projects.models import Project

User = get_user_model()

PASSWORD = "teamfinder123"

USERS = [
    ("anna@example.com", "Анна", "Смирнова", "+79000000001", "Фронтенд, React и немного дизайна."),
    ("ivan@example.com", "Иван", "Петров", "+79000000002", "Бэкенд на Django, люблю чистые API."),
    ("olga@example.com", "Ольга", "Кузнецова", "+79000000003", "Дизайнер интерфейсов, Figma."),
    ("pavel@example.com", "Павел", "Соколов", "+79000000004", "Мобильная разработка, Swift."),
]

PROJECTS = [
    ("anna@example.com", "Трекер привычек", "Веб-приложение для привычек с напоминаниями."),
    ("ivan@example.com", "Бот для расписания", "Телеграм-бот, который присылает расписание пар."),
    ("olga@example.com", "Дизайн-система", "Набор компонентов и гайдлайнов для студпроектов."),
    ("pavel@example.com", "Приложение для пробежек", "iOS-приложение с картой маршрутов."),
    ("ivan@example.com", "Каталог библиотек", "Сайт с подборкой полезных Python-библиотек."),
]


class Command(BaseCommand):
    help = "Создаёт тестовых пользователей и проекты"

    def handle(self, *args, **options):
        users = {}
        for email, name, surname, phone, about in USERS:
            user = User.objects.filter(email=email).first()
            if user is None:
                user = User.objects.create_user(
                    email=email, password=PASSWORD, name=name, surname=surname,
                    phone=phone, about=about,
                )
            users[email] = user

        for email, name, description in PROJECTS:
            owner = users[email]
            project, created = Project.objects.get_or_create(
                name=name, owner=owner, defaults={"description": description}
            )
            if created:
                project.participants.add(owner)

        anna, ivan, olga, pavel = (users[u[0]] for u in USERS)
        bot = Project.objects.get(name="Бот для расписания")
        habits = Project.objects.get(name="Трекер привычек")
        bot.participants.add(anna, olga)
        habits.participants.add(pavel)
        anna.favorites.add(bot)
        olga.favorites.add(habits, bot)
        pavel.favorites.add(habits)

        self.stdout.write(self.style.SUCCESS(
            f"Готово: пользователей {len(users)}, проектов {Project.objects.count()}, "
            f"пароль у всех {PASSWORD}"
        ))
