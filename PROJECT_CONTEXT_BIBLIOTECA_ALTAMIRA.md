```md
# 📚 Sistema de Gestión de Préstamos

## Biblioteca Municipal “Rafael Altamira”

# Documento Integral de Contexto para Desarrollo con IA

## 1️⃣ Contexto General del Proyecto

### 1.1 Tipo de organización

- Biblioteca Municipal pública.
- Tamaño medio.
- ~4.500 usuarios registrados.
- 6 empleados (1 directora, 3 bibliotecarios, 2 auxiliares).
- Servicio continuo al público.
- Presupuesto limitado.
- Baja capacitación técnica del personal.

### 1.2 Problema Actual

La gestión actual es manual o semi-manual:

- Hojas Excel.
- Registros en papel.
- Carnés físicos.
- Verificación manual de disponibilidad.

#### Problemas detectados

- Retrasos en actualización.
- Pérdidas de datos.
- Errores en reservas.
- No disponibilidad en tiempo real.
- Sobrecarga administrativa.
- Informes poco fiables.

### 1.3 Objetivo del Proyecto

Modernizar y digitalizar la gestión de:

- Usuarios
- Títulos
- Ejemplares
- Préstamos
- Devoluciones

Manteniendo:

- Simplicidad
- Bajo coste
- Fácil uso
- Continuidad del servicio

## 2️⃣ Alcance del MVP (Versión Inicial Implementable)

### ✅ Incluido en MVP

- Autenticación interna
- Gestión básica de usuarios lectores
- Gestión básica de títulos
- Gestión básica de ejemplares
- Registro de préstamos
- Registro de devoluciones
- Validación automática de disponibilidad
- Listado de préstamos activos
- Consulta de disponibilidad en tiempo real

### ❌ Excluido del MVP

- Reservas
- Informes avanzados
- Multas
- Gestión de actividades
- Auditoría avanzada
- Roles complejos
- Integraciones externas

## 3️⃣ Historias de Usuario Incluidas en el MVP

Incluye:

- HU-01 Alta usuario lector
- HU-02 Modificar usuario lector
- HU-03 Consultar usuario lector
- HU-06 Alta título
- HU-07 Alta ejemplar
- HU-09 Consultar estado ejemplar
- HU-12 Registrar préstamo
- HU-13 Validación disponibilidad
- HU-14 Consultar préstamos activos
- HU-15 Registrar devolución
- HU-16 Validar préstamo activo
- HU-22 Consulta disponibilidad en tiempo real
- HU-29 Autenticación básica

## 4️⃣ Reglas de Negocio Consolidadas

### 4.1 Confirmadas

- RN-01: No se puede prestar ejemplar no disponible.
- RN-02: Todo préstamo debe registrar fecha inicio y prevista devolución.
- RN-03: Un ejemplar solo puede tener un préstamo activo.
- RN-05: Toda operación debe quedar registrada.
- Estado ejemplar derivado del préstamo activo.
- Solo usuarios autenticados pueden operar.

### 4.2 Inferidas y Adoptadas para MVP

- Usuario debe estar ACTIVO para recibir préstamo.
- Préstamo activo = fecha_devolucion NULL.
- Devolución asigna fecha automáticamente.
- No se permiten eliminaciones físicas desde interfaz.
- IDs únicos por entidad.

### 4.3 Pendientes de Validación

- Límite máximo de préstamos por usuario.
- Duración estándar del préstamo.
- Bloqueo por vencimiento.
- Gestión de ejemplares dañados.
- Eliminación lógica vs física.

## 5️⃣ Estados del Sistema

### UsuarioBiblioteca

- ACTIVO
- INACTIVO

Transiciones:

- ACTIVO ↔ INACTIVO

### Ejemplar (estado derivado)

- Disponible
- Prestado

Transiciones:

- Disponible → Prestado (crear préstamo)
- Prestado → Disponible (registrar devolución)

### Préstamo

- ACTIVO (fecha_devolucion NULL)
- CERRADO (fecha_devolucion no NULL)

Transición:

- ACTIVO → CERRADO

## 6️⃣ Modelo de Datos

### Entidades

- UsuarioSistema (Django User)
- UsuarioBiblioteca
- Rol (simplificado con is_staff)
- Titulo
- Ejemplar
- Prestamo
- Reserva (no implementada en MVP)
- Auditoría (simplificada con timestamps)

### UsuarioBiblioteca

- id (PK)
- codigo (unique)
- nombre
- tipo
- contacto
- estado (ACTIVO/INACTIVO)
- created_at
- updated_at

### Titulo

- id
- codigo (unique)
- nombre
- autor
- created_at

### Ejemplar

- id
- codigo (unique)
- titulo (FK → Titulo)
- created_at

Estado derivado dinámicamente.

### Prestamo

- id
- usuario (FK → UsuarioBiblioteca, PROTECT)
- ejemplar (FK → Ejemplar, PROTECT)
- fecha_inicio
- fecha_prevista_devolucion
- fecha_devolucion (nullable)
- created_at

## 7️⃣ Relaciones y Cardinalidades

```text
UsuarioBiblioteca (1) ────< (N) Prestamo
Titulo (1) ────< (N) Ejemplar
Ejemplar (1) ────< (N) Prestamo
```

Regla crítica:

- Solo un préstamo ACTIVO por ejemplar.

## 8️⃣ Reglas de Integridad

- Unicidad de códigos.
- No doble préstamo activo.
- Integridad referencial con PROTECT.
- Fecha prevista ≥ fecha inicio.
- Fecha devolución ≥ fecha inicio.

## 9️⃣ Arquitectura Técnica del Proyecto

### 9.1 Stack

- Python 3.12
- Django 5.x
- SQLite
- Django Auth
- Django Admin
- Bootstrap CDN

### 9.2 Nombre del Proyecto

```text
biblioteca_altamira
```

### 9.3 App única

```text
core
```

### 9.4 Estructura

```text
biblioteca_altamira/
│
├── biblioteca_altamira/
│   ├── settings.py
│   ├── urls.py
│
├── core/
│   ├── models.py
│   ├── views.py
│   ├── forms.py
│   ├── services.py
│   ├── admin.py
│   ├── urls.py
│   ├── tests.py
│   └── templates/core/
│
└── manage.py
```

## 🔟 Arquitectura Interna

### Modelos

Definen estructura y validaciones básicas.

### Servicios (services.py)

Contienen lógica de negocio:

- crear_prestamo()
- registrar_devolucion()

Evitan lógica en views.

### Formularios

ModelForms para:

- UsuarioBiblioteca
- Titulo
- Ejemplar
- Prestamo

### Vistas

- ListView
- CreateView
- UpdateView
- DetailView
- Función específica para devolución

### Plantillas

- base.html
- dashboard.html
- CRUD simples
- Bootstrap CDN

## 1️⃣1️⃣ Seguridad

- Login obligatorio.
- Uso de @login_required.
- is_staff para acceso.
- No roles complejos en MVP.

## 1️⃣2️⃣ Estrategia de Trazabilidad

- created_at
- updated_at
- Tabla Prestamo como historial natural.
- No auditoría avanzada.

## 1️⃣3️⃣ Datos de Ejemplo

Opciones:

- fixtures JSON
- management command seed_data

Recomendado: management command para entrenamiento con IA.

## 1️⃣4️⃣ Decisiones de Simplificación del MVP

- ✅ Sin reservas
- ✅ Sin multas
- ✅ Sin límite de préstamos
- ✅ Sin estados persistentes complejos
- ✅ Sin microservicios
- ✅ Sin DRF
- ✅ Sin arquitectura hexagonal

## 1️⃣5️⃣ Flujo Principal del Sistema

### Crear préstamo

```text
View
 → Form
   → Service.crear_prestamo()
       → Validaciones dominio
       → Guardar
```

### Registrar devolución

```text
View
 → Service.registrar_devolucion()
       → Validar activo
       → Set fecha_devolucion
       → Guardar
```

## 1️⃣6️⃣ Casos Conflictivos Identificados

- Condición de carrera en préstamo simultáneo.
- Desactivar usuario con préstamo activo.
- Edición de IDs.
- Fecha prevista anterior a inicio.
- Eliminación con dependencias.

Solución MVP:

- Validaciones en servicio.
- PROTECT en FKs.
- No permitir eliminación desde interfaz.

## ✅ Resultado Final

Este documento define completamente:

- Contexto del negocio
- Requisitos
- Historias del MVP
- Reglas de negocio
- Estados
- Modelo de datos
- Relaciones
- Restricciones
- Arquitectura técnica
- Estructura de proyecto
- Decisiones de simplificación

Es suficiente para que una IA:

- Genere models.py
- Genere forms.py
- Genere services.py
- Genere views.py
- Genere plantillas
- Genere tests
- Configure settings
- Prepare migraciones
- Cree datos de prueba
```