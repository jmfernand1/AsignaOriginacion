# 📋 Sistema de Asignación de Casos

Sistema automatizado para la asignación inteligente de casos a agentes basado en múltiples criterios de priorización y capacidad disponible.

## 🎯 Descripción

Este sistema permite gestionar la asignación automática de casos a agentes de trabajo, optimizando la distribución según:

- **Capacidad disponible** de cada agente
- **Prioridad** del tipo de caso
- **Antigüedad** del caso (tiempo en el sistema)
- **Estado de vencimiento** (casos con más de 24 horas)
- **Criterios especiales** (fin de mes + póliza asociada)

El algoritmo de asignación calcula un score ponderado para cada caso y los distribuye entre los agentes activos con capacidad disponible, priorizando aquellos con mayor score.

## ✨ Características Principales

- ✅ **CRUD completo** para Agentes, Tipos de Caso y Casos
- ✅ **Panel de asignación automática** con visualización en tiempo real
- ✅ **Dashboard** con estadísticas del sistema
- ✅ **API REST** completa para integración con otros sistemas
- ✅ **Interfaz web intuitiva** con diseño minimalista
- ✅ **Algoritmo de scoring** configurable por pesos
- ✅ **Gestión de capacidad diaria** por agente
- ✅ **Auto-refresh** del panel cada 30 segundos
- ✅ **Filtros** de búsqueda por estado de casos

## 🛠️ Tecnologías Utilizadas

- **Backend**: Django 5.2.8
- **API**: Django REST Framework
- **Base de Datos**: SQLite (desarrollo)
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Estilos**: CSS personalizado con variables CSS
- **Idioma**: Español (Colombia)
- **Zona Horaria**: America/Bogota

## 📊 Modelos del Sistema

### 1. Agente
Representa a los agentes que pueden recibir asignaciones de casos.

**Campos:**
- `nombre`: Nombre del agente (único)
- `capacidad_diaria`: Número máximo de casos que puede atender por día
- `casos_asignados_hoy`: Contador de casos asignados en el día actual
- `activo`: Estado del agente (solo los activos reciben asignaciones)
- `fecha_ultima_reseteo`: Fecha del último reseteo de contador

**Propiedades:**
- `capacidad_disponible`: Calcula la capacidad restante del día

### 2. TipoCaso
Define los diferentes tipos de casos con sus niveles de prioridad.

**Campos:**
- `nombre`: Nombre del tipo de caso (único)
- `prioridad_nivel`: Nivel de prioridad (mayor número = mayor prioridad)

### 3. Caso
Representa un caso individual a ser asignado.

**Campos:**
- `id_caso`: Identificador único del caso
- `fecha_ingreso`: Fecha de ingreso al sistema
- `hora_ingreso`: Hora de ingreso al sistema
- `tipo_caso`: Relación con TipoCaso
- `poliza`: Número de póliza (opcional)
- `estado`: Estado del caso (pendiente, asignado, cerrado)
- `agente_asignado`: Agente asignado (si aplica)
- `fecha_asignacion`: Fecha/hora de asignación
- `score`: Puntuación calculada para priorización
- `antiguedad_horas`: Horas desde el ingreso
- `es_vencido`: Indica si tiene más de 24 horas
- `es_fin_de_mes`: Indica si ingresó en fin de mes (≥26)
- `tiene_poliza`: Indica si tiene póliza asociada

### 4. EjecucionAsignacion
Registra cada ejecución del algoritmo de asignación.

**Campos:**
- `ejecutado_en`: Fecha/hora de ejecución
- `total_casos_considerados`: Casos evaluados
- `total_asignados`: Casos asignados exitosamente
- `total_pendientes_capacidad`: Casos que quedaron pendientes por falta de capacidad

## 🧮 Algoritmo de Scoring

El sistema calcula un score para cada caso basado en pesos configurables:

```python
PESO_VENCIDO = 1000          # Casos con más de 24 horas
PESO_FINMES_POLIZA = 300     # Casos de fin de mes con póliza
PESO_TIPO_CASO = 50          # Multiplicador de prioridad del tipo
PESO_ANTIGUEDAD_HORA = 1     # Por cada hora de antigüedad
```

**Fórmula del Score:**
```
score = 0
si es_vencido (>24h):
    score += 1000
si es_fin_de_mes (día ≥26) Y tiene_poliza:
    score += 300
score += prioridad_tipo * 50
score += antiguedad_horas * 1
```

**Proceso de Asignación:**
1. Resetear contadores de agentes si es un nuevo día
2. Obtener casos pendientes
3. Calcular score para cada caso
4. Ordenar casos por score (mayor a menor) y antigüedad
5. Para cada caso, asignar al agente con mayor capacidad disponible
6. Si no hay agentes con capacidad, el caso queda pendiente
7. Guardar cambios y crear registro de ejecución

## 🚀 Instalación y Configuración

### Requisitos Previos
- Python 3.11+
- pip

### Pasos de Instalación

1. **Clonar el repositorio**
```bash
git clone <url-del-repositorio>
cd <nombre-del-proyecto>
```

2. **Crear entorno virtual**
```bash
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
```

3. **Instalar dependencias**
```bash
pip install -r requirements.txt
```

4. **Aplicar migraciones**
```bash
python manage.py migrate
```

5. **Crear superusuario (opcional)**
```bash
python manage.py createsuperuser
```

6. **Cargar datos de prueba (opcional)**
```bash
python etl_asignador.py
```

7. **Iniciar servidor de desarrollo**
```bash
python manage.py runserver
```

8. **Acceder a la aplicación**
- Interfaz web: `http://localhost:8000/`
- Panel de asignación: `http://localhost:8000/panel/`
- Admin de Django: `http://localhost:8000/admin/`
- API REST: `http://localhost:8000/api/`

## 📱 Uso de la Interfaz Web

### Dashboard Principal
Muestra estadísticas generales del sistema:
- Total de agentes activos
- Total de casos en el sistema
- Casos pendientes de asignación
- Casos asignados
- Accesos rápidos a cada módulo

### Gestión de Agentes
**Ruta**: `/agentes/`

Permite:
- ✅ Listar todos los agentes
- ✅ Crear nuevos agentes
- ✅ Editar agentes existentes
- ✅ Eliminar agentes
- 📊 Ver capacidad disponible en tiempo real

### Gestión de Tipos de Caso
**Ruta**: `/tipos-caso/`

Permite:
- ✅ Listar tipos de caso
- ✅ Crear nuevos tipos
- ✅ Editar prioridades
- ✅ Eliminar tipos
- 🎯 Configurar niveles de prioridad (1-10)

### Gestión de Casos
**Ruta**: `/casos/`

Permite:
- ✅ Listar todos los casos
- ✅ Filtrar por estado (pendiente, asignado, cerrado)
- ✅ Crear nuevos casos
- ✅ Editar casos existentes
- ✅ Eliminar casos
- 📋 Ver información detallada (score, agente, póliza)

### Panel de Asignación
**Ruta**: `/panel/`

Características:
- 🚀 Botón para ejecutar asignación automática
- 📊 Visualización de resultados en tiempo real
- 📈 Contador de casos asignados y pendientes
- 🔄 Auto-refresh cada 30 segundos
- 📋 Tablas de casos asignados y pendientes
- ⚡ Feedback visual durante la ejecución

## 🔌 API REST

### Endpoints Disponibles

#### Agentes
- `GET /api/agentes/` - Listar agentes
- `POST /api/agentes/` - Crear agente
- `GET /api/agentes/{id}/` - Detalle de agente
- `PUT /api/agentes/{id}/` - Actualizar agente
- `DELETE /api/agentes/{id}/` - Eliminar agente

#### Tipos de Caso
- `GET /api/tipos-caso/` - Listar tipos
- `POST /api/tipos-caso/` - Crear tipo
- `GET /api/tipos-caso/{id}/` - Detalle de tipo
- `PUT /api/tipos-caso/{id}/` - Actualizar tipo
- `DELETE /api/tipos-caso/{id}/` - Eliminar tipo

#### Casos
- `GET /api/casos/` - Listar casos
- `POST /api/casos/` - Crear caso
- `GET /api/casos/{id}/` - Detalle de caso
- `PUT /api/casos/{id}/` - Actualizar caso
- `DELETE /api/casos/{id}/` - Eliminar caso
- `POST /api/casos/bulk_upsert/` - Creación/actualización masiva

#### Asignaciones
- `GET /api/asignaciones/` - Listar ejecuciones
- `POST /api/asignaciones/run/` - Ejecutar algoritmo de asignación

### Ejemplos de Uso de la API

**Ejecutar Asignación:**
```bash
curl -X POST http://localhost:8000/api/asignaciones/run/ \
  -H "Content-Type: application/json"
```

**Crear Caso:**
```bash
curl -X POST http://localhost:8000/api/casos/ \
  -H "Content-Type: application/json" \
  -d '{
    "id_caso": "CASO-001",
    "fecha_ingreso": "2024-01-15",
    "hora_ingreso": "10:30:00",
    "tipo_caso": 1,
    "poliza": "POL-123456"
  }'
```

## 🎨 Diseño de la Interfaz

### Paleta de Colores
- **Verde Agua Marina**: `#7FFFD4` (principal)
- **Verde Aqua Oscuro**: `#40E0D0` (hover/énfasis)
- **Azul**: `#4A90E2` (complementario)
- **Azul Oscuro**: `#2E5C8A` (contraste)
- **Fondo Claro**: `#F8FFFE`
- **Blanco**: `#FFFFFF`

### Características de Diseño
- ✨ Minimalista y limpio
- 📱 Responsive (adaptable a móviles)
- 🎯 Enfocado en usabilidad
- 🌊 Gradientes suaves
- 💫 Transiciones fluidas
- 📊 Cards con sombras sutiles
- 🎨 Badges de estado con colores semánticos

## 📂 Estructura del Proyecto

```
/workspace/
├── app_asignacion/          # Aplicación principal
│   ├── migrations/          # Migraciones de base de datos
│   ├── __init__.py
│   ├── admin.py            # Configuración del admin
│   ├── apps.py             # Configuración de la app
│   ├── models.py           # Modelos de datos
│   ├── serializers.py      # Serializadores DRF
│   ├── services.py         # Lógica del algoritmo
│   ├── urls.py             # Rutas de la app
│   ├── views.py            # Vistas y controladores
│   └── tests.py            # Tests unitarios
├── modeloAsig/             # Configuración del proyecto
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py         # Configuración Django
│   ├── urls.py             # Rutas principales
│   └── wsgi.py
├── templates/              # Templates HTML
│   └── app_asignacion/
│       ├── base.html                      # Template base
│       ├── home.html                      # Dashboard
│       ├── agente_list.html              # Lista de agentes
│       ├── agente_form.html              # Formulario agente
│       ├── agente_confirm_delete.html    # Confirmación eliminación
│       ├── tipocaso_list.html            # Lista tipos caso
│       ├── tipocaso_form.html            # Formulario tipo caso
│       ├── tipocaso_confirm_delete.html  # Confirmación eliminación
│       ├── caso_list.html                # Lista casos
│       ├── caso_form.html                # Formulario caso
│       ├── caso_confirm_delete.html      # Confirmación eliminación
│       └── panel_asignacion.html         # Panel de asignación
├── agentes_dummy.csv       # Datos de prueba: agentes
├── casos_dummy.csv         # Datos de prueba: casos
├── tipos_dummy.csv         # Datos de prueba: tipos
├── etl_asignador.py        # Script para cargar datos de prueba
├── manage.py               # CLI de Django
├── requirements.txt        # Dependencias Python
└── README.md              # Este archivo
```

## 🧪 Testing

Para ejecutar las pruebas:
```bash
python manage.py test app_asignacion
```

## 🔧 Configuración Avanzada

### Ajustar Pesos del Algoritmo
Edita `/workspace/app_asignacion/services.py`:
```python
PESO_VENCIDO = 1000          # Ajusta según necesidad
PESO_FINMES_POLIZA = 300     # Ajusta según necesidad
PESO_TIPO_CASO = 50          # Ajusta según necesidad
PESO_ANTIGUEDAD_HORA = 1     # Ajusta según necesidad
```

### Cambiar Zona Horaria
Edita `/workspace/modeloAsig/settings.py`:
```python
TIME_ZONE = 'America/Bogota'  # Cambia según tu ubicación
```

## 📝 Notas Importantes

- Los contadores de casos asignados se resetean automáticamente cada día
- Solo los agentes marcados como "activos" reciben asignaciones
- Los casos se asignan al agente con mayor capacidad disponible
- El panel se actualiza automáticamente cada 30 segundos
- Los casos vencidos (>24h) tienen máxima prioridad

## 🤝 Contribución

Para contribuir al proyecto:
1. Fork el repositorio
2. Crea una rama para tu feature (`git checkout -b feature/nueva-funcionalidad`)
3. Commit tus cambios (`git commit -m 'Agregar nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT.

## 👥 Autor

Sistema desarrollado para optimizar la asignación de casos en procesos de originación.

## 🆘 Soporte

Para reportar bugs o solicitar nuevas funcionalidades, por favor abre un issue en el repositorio.

---

**Última actualización**: Noviembre 2024