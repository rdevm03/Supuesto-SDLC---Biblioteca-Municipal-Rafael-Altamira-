"""
Django settings for biblioteca_altamira project.

MVP Biblioteca Municipal “Rafael Altamira”.

Decisiones:
- Django estándar (sin librerías externas) para simplicidad.
- SQLite para arrancar rápido.
- Una app única `core` en MVP.
- Plantillas: `templates/` global + `core/templates/` por app (APP_DIRS=True).
- Estáticos: `static/` en dev, con `STATIC_ROOT` preparado para producción.
- Auth: login/logout estándar, redirecciones configuradas.
"""

from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
# MVP: permitimos configurar por variable de entorno; en producción, SIEMPRE definir DJANGO_SECRET_KEY.
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "django-insecure-cambia-esto-en-produccion")

# SECURITY WARNING: don't run with debug turned on in production!
# MVP: DEBUG=1 por defecto; en producción usar DJANGO_DEBUG=0.
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

# MVP: hosts locales por defecto; en producción configurar DJANGO_ALLOWED_HOSTS="dominio.com,otra.com"
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h.strip()]

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",  # app única del MVP
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",  # requerido para auth
    "django.contrib.messages.middleware.MessageMiddleware",      # mensajes flash
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "biblioteca_altamira.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Plantillas globales (base, registration/login.html)
        "DIRS": [BASE_DIR / "templates"],
        # Plantillas dentro de apps (core/templates/core/...)
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",  # necesario para admin/auth
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "biblioteca_altamira.wsgi.application"

# Database (SQLite para MVP)
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# Password validation (estándar Django)
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Internationalization
LANGUAGE_CODE = "es-es"
TIME_ZONE = "Europe/Madrid"
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]  # dev
STATIC_ROOT = BASE_DIR / "staticfiles"    # prod (collectstatic)

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Auth básica
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "core:dashboard"
LOGOUT_REDIRECT_URL = "login"
