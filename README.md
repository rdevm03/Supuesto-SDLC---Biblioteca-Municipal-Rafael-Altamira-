# Biblioteca Altamira (MVP)

Esqueleto inicial del sistema de gestión de préstamos (MVP) para la Biblioteca Municipal “Rafael Altamira”.

## Stack (MVP)
- Python 3.12
- Django 5.x
- SQLite
- Bootstrap (CDN)

## Arranque (Windows PowerShell)
```powershell
# crear venv (si no existe) + instalar deps
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# migrar y crear usuario admin
py manage.py migrate
py manage.py createsuperuser

# ejecutar
py manage.py runserver
```

## Tests (MVP)
Estrategia:
- Tests de integración ligeros con `django.test.TestCase` + `Client`.
- Cubren el flujo principal: login, alta de entidades, préstamo/devolución, reserva e informe.

Comando:
```powershell
py manage.py test -v 2
```

Notas:
- Se usa una base de datos de test (SQLite en memoria), se crea y destruye automáticamente.
- Tener el `runserver` corriendo no interfiere con los tests.

URLs:
- App (requiere login): http://127.0.0.1:8000/
- Login: http://127.0.0.1:8000/accounts/login/
- Admin: http://127.0.0.1:8000/admin/

## Notas de arquitectura
- App única: `core` (simplicidad del MVP).
- Lógica de negocio irá en `core/services.py` para evitar reglas en views.
- Autenticación: Django estándar; permisos simplificados con `is_staff`.
