"""
Tests de autenticación y acceso (MVP).

Cobertura:
- login correcto
- login incorrecto (muestra mensaje)
- acceso a ruta protegida sin autenticación (redirige a login con ?next=)
"""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse


User = get_user_model()


class AuthTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="staff", password="staffpass", is_staff=True)

    def test_login_correcto(self):
        resp = self.client.post(
            reverse("login"),
            data={"username": "staff", "password": "staffpass"},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        # Mensaje de LoginView.form_valid()
        self.assertContains(resp, "Sesión iniciada correctamente.", status_code=200)

    def test_login_incorrecto(self):
        resp = self.client.post(
            reverse("login"),
            data={"username": "staff", "password": "wrong"},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Credenciales incorrectas.", status_code=200)

    def test_acceso_ruta_protegida_sin_autenticacion(self):
        # /usuarios/ está protegido por staff_required
        resp = self.client.get(reverse("core:usuarios_list"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/accounts/login/", resp["Location"])
        self.assertIn("next=", resp["Location"])
