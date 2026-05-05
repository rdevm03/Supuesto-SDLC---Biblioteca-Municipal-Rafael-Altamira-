# Biblioteca Altamira (MVP)

Esqueleto inicial del sistema de gestión de préstamos (MVP) para la Biblioteca Municipal “Rafael Altamira”.

## Documentación

[Analisis Funcional y Requisitos](docs/pdf/Analisis_Funcional_&_Requisitos.pdf)

[Historias de Usuario](docs/pdf/HISTORIAS_DE_USUARIO.pdf)

[Diseño técnico y Propuesta Tecnológica](docs/pdf/DISEÑO_TÉCNICO_Y_PROPUESTA_TECNOLÓGICA.pdf)

[Plan de Pruebas](docs/pdf/PLAN_DE_PRUEBAS.pdf)

## Capturas principales
Pantallas de Login
![Pantalla de login](docs/Fotos/SDLC_login.png)

![Pantalla de login(admin)](docs/Fotos/SDLC_login_Admin.png)

Pantalla Principal
![Pantalla de Principal](docs/Fotos/SDLC_Principal.png)

Opciones
![Pantalla de Usuarios](docs/Fotos/SDLC_Usuarios.png)

![Pantalla de Catalogo](docs/Fotos/SDLC_Catalogo.png)

![Pantalla de Prestamos](docs/Fotos/SDLC_Prestamos.png)

![Pantalla de Reservas](docs/Fotos/SDLC_Reservas.png)

![Pantalla de Informes](docs/Fotos/SDLC_Informes.png)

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
