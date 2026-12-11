import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from .models import Project

User = get_user_model()
TEMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class ProjectsTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.owner = User.objects.create_user(
            email="owner@test.ru", password="pass12345", name="Анна", surname="Смирнова"
        )
        self.other = User.objects.create_user(
            email="other@test.ru", password="pass12345", name="Иван", surname="Петров"
        )
        self.project = Project.objects.create(name="Трекер", owner=self.owner)
        self.project.participants.add(self.owner)

    def test_root_redirects_to_list(self):
        self.assertRedirects(self.client.get("/"), "/projects/list/")

    def test_list_paginated_by_12(self):
        for i in range(13):
            Project.objects.create(name=f"Проект {i}", owner=self.owner)
        response = self.client.get("/projects/list/")
        self.assertEqual(len(response.context["page_obj"]), 12)
        self.assertEqual(response.context["page_obj"][0].name, "Проект 12")

    def test_create_project(self):
        self.client.force_login(self.other)
        response = self.client.post("/projects/create-project/", {
            "name": "Новый", "description": "", "github_url": "", "status": "open",
        })
        project = Project.objects.get(name="Новый")
        self.assertRedirects(response, f"/projects/{project.id}/")
        self.assertEqual(project.owner, self.other)
        self.assertIn(self.other, project.participants.all())

    def test_create_needs_login(self):
        response = self.client.get("/projects/create-project/")
        self.assertIn("/users/login/", response.url)

    def test_github_validation(self):
        self.client.force_login(self.owner)
        response = self.client.post(f"/projects/{self.project.id}/edit/", {
            "name": "Трекер", "github_url": "https://example.com/x", "status": "open",
        })
        self.assertContains(response, "должна вести на GitHub")

    def test_only_owner_can_edit(self):
        self.client.force_login(self.other)
        response = self.client.get(f"/projects/{self.project.id}/edit/")
        self.assertEqual(response.status_code, 403)

    def test_complete(self):
        self.client.force_login(self.owner)
        response = self.client.post(f"/projects/{self.project.id}/complete/")
        self.assertEqual(response.json(), {"status": "ok", "project_status": "closed"})
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "closed")

    def test_complete_not_owner(self):
        self.client.force_login(self.other)
        response = self.client.post(f"/projects/{self.project.id}/complete/")
        self.assertEqual(response.status_code, 403)

    def test_toggle_participate(self):
        self.client.force_login(self.other)
        url = f"/projects/{self.project.id}/toggle-participate/"
        self.assertTrue(self.client.post(url).json()["participant"])
        self.assertIn(self.other, self.project.participants.all())
        self.assertFalse(self.client.post(url).json()["participant"])
        self.assertNotIn(self.other, self.project.participants.all())

    def test_toggle_favorite(self):
        self.client.force_login(self.other)
        url = f"/projects/{self.project.id}/toggle-favorite/"
        self.assertEqual(self.client.post(url).json(), {"status": "ok", "favorited": True})
        response = self.client.get("/projects/favorites/")
        self.assertEqual(list(response.context["projects"]), [self.project])
        self.assertEqual(self.client.post(url).json(), {"status": "ok", "favorited": False})

    def test_guest_cannot_favorite(self):
        response = self.client.post(f"/projects/{self.project.id}/toggle-favorite/")
        self.assertEqual(response.status_code, 401)

    def test_favorites_only_for_logged_in(self):
        response = self.client.get("/projects/favorites/")
        self.assertIn("/users/login/", response.url)
