import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from projects.models import Project

User = get_user_model()
TEMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class UsersTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.ivan = User.objects.create_user(
            email="ivan@test.ru", password="pass12345", name="Иван", surname="Петров"
        )
        self.anna = User.objects.create_user(
            email="anna@test.ru", password="pass12345", name="Анна", surname="Смирнова"
        )

    def test_avatar_generated_on_create(self):
        self.assertTrue(self.ivan.avatar.name.startswith("avatars/avatar_"))

    def test_register_redirects_to_login(self):
        response = self.client.post("/users/register/", {
            "name": "Олег", "surname": "Орлов", "email": "oleg@test.ru", "password": "pass12345",
        })
        self.assertRedirects(response, "/users/login/")
        self.assertTrue(User.objects.filter(email="oleg@test.ru").exists())

    def test_login_by_email(self):
        response = self.client.post(
            "/users/login/", {"email": "ivan@test.ru", "password": "pass12345"}
        )
        self.assertRedirects(response, "/projects/list/")

    def test_login_wrong_password(self):
        response = self.client.post(
            "/users/login/", {"email": "ivan@test.ru", "password": "wrong"}
        )
        self.assertContains(response, "Неверный имейл или пароль")

    def test_logout(self):
        self.client.force_login(self.ivan)
        response = self.client.get("/users/logout/")
        self.assertRedirects(response, "/projects/list/")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_user_detail(self):
        response = self.client.get(f"/users/{self.ivan.id}/")
        self.assertContains(response, "Иван Петров")

    def edit(self, **data):
        base = {"name": "Иван", "surname": "Петров", "about": "", "phone": "89001234567",
                "github_url": ""}
        base.update(data)
        return self.client.post("/users/edit-profile/", base)

    def test_edit_profile_normalizes_phone(self):
        self.client.force_login(self.ivan)
        response = self.edit()
        self.assertRedirects(response, f"/users/{self.ivan.id}/")
        self.ivan.refresh_from_db()
        self.assertEqual(self.ivan.phone, "+79001234567")

    def test_phone_must_be_unique(self):
        self.anna.phone = "+79001234567"
        self.anna.save()
        self.client.force_login(self.ivan)
        response = self.edit(phone="89001234567")
        self.assertContains(response, "уже указан у другого пользователя")

    def test_phone_format(self):
        self.client.force_login(self.ivan)
        response = self.edit(phone="12345")
        self.assertContains(response, "8XXXXXXXXXX")

    def test_github_only(self):
        self.client.force_login(self.ivan)
        response = self.edit(github_url="https://gitlab.com/ivan")
        self.assertContains(response, "должна вести на GitHub")

    def test_edit_profile_needs_login(self):
        response = self.client.get("/users/edit-profile/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/users/login/", response.url)

    def test_change_password(self):
        self.client.force_login(self.ivan)
        response = self.client.post("/users/change-password/", {
            "old_password": "pass12345",
            "new_password1": "newpass12345",
            "new_password2": "newpass12345",
        })
        self.assertRedirects(response, f"/users/{self.ivan.id}/")
        self.ivan.refresh_from_db()
        self.assertTrue(self.ivan.check_password("newpass12345"))

    def test_users_list_newest_first(self):
        response = self.client.get("/users/list/")
        users = list(response.context["page_obj"])
        self.assertEqual(users[0], self.anna)

    def test_filters(self):
        project = Project.objects.create(name="Проект Анны", owner=self.anna)
        project.participants.add(self.anna, self.ivan)
        self.ivan.favorites.add(project)
        self.client.force_login(self.ivan)
        for name in ("owners-of-favorite-projects", "owners-of-participating-projects"):
            response = self.client.get(f"/users/list/?filter={name}")
            self.assertEqual(list(response.context["participants"]), [self.anna])
        self.client.force_login(self.anna)
        for name in ("interested-in-my-projects", "participants-of-my-projects"):
            response = self.client.get(f"/users/list/?filter={name}")
            self.assertEqual(list(response.context["participants"]), [self.ivan])

    def test_filter_ignored_for_guest(self):
        response = self.client.get("/users/list/?filter=participants-of-my-projects")
        self.assertEqual(response.context["active_filter"], "")
        self.assertEqual(len(response.context["participants"]), 2)
