# XR Proyecto Manufactura - Cotizador

Módulo de cotización avanzada para proyectos de manufactura customizada en Odoo 17.

## Características Principales

### 🎯 Componentes Anidados Recursivos
- Sistema de componentes jerárquicos sin límite de niveles (recomendado máx. 5)
- Tres tipos de componentes:
  - **Simple**: Solo tiene BoM (Lista de Materiales)
  - **Agrupador**: Solo tiene sub-componentes (sin BoM propia)
  - **Mixto**: Tiene BoM propia + sub-componentes

### 💰 Cálculo Automático de Costos
- Cálculo desde BoM (materiales + operaciones)
- Conversión multimoneda DOP → USD automática
- Costos recursivos: suma de costos propios + costos de hijos
- Trazabilidad completa de materiales y mano de obra

### 📊 Gestión de Márgenes de Utilidad
- Margen global a nivel de orden de venta
- Margen personalizado por línea individual
- Precio final = Costo + Margen aplicado

### 🌐 Multimoneda
- Moneda base: DOP (Peso Dominicano)
- Moneda de venta: USD (Dólar)
- Tasa de cambio del sistema Odoo
- Opción de ajuste manual de tasa

### 🎨 Visualización HTML Jerárquica
- Campo HTML visual con componentes en árbol
- Desglose de costos por componente
- Indicadores de tipo de componente
- Totales consolidados

## Estructura del Módulo

```
xr_proyecto_manufactura/
├── __init__.py
├── __manifest__.py
├── README.md
├── models/
│   ├── __init__.py
│   ├── sale_order.py                      # Herencia: margen global
│   ├── sale_order_line.py                 # Herencia: componentes + HTML
│   └── sale_order_line_component.py       # Modelo recursivo de componentes
├── wizards/
│   ├── __init__.py
│   ├── sale_order_component_wizard.py     # Wizard principal de gestión
│   └── sale_order_add_component_wizard.py # Wizard para agregar componente
├── views/
│   ├── sale_order_views.xml
│   ├── sale_order_line_views.xml
│   └── sale_order_line_component_views.xml
├── wizards/
│   ├── sale_order_component_wizard_views.xml
│   └── sale_order_add_component_wizard_views.xml
└── security/
    └── ir.model.access.csv
```

## Dependencias

- `sale_management`: Gestión de ventas
- `mrp`: Lista de Materiales (BoM) y operaciones
- `account`: Multimoneda y conversiones

## Instalación

1. Copiar el módulo a la carpeta de addons de Odoo
2. Actualizar lista de aplicaciones
3. Buscar "XR Proyecto Manufactura - Cotizador"
4. Instalar

## Uso

### Paso 1: Configurar Margen Global (Opcional)
En la orden de venta, configurar el margen de utilidad global (%) que se aplicará a todas las líneas.

### Paso 2: Agregar Producto a Cotización
Agregar una línea de venta con el producto final.

### Paso 3: Abrir Wizard de Componentes
Hacer clic en el botón **"Gestionar Componentes"** en la línea de venta.

### Paso 4: Configurar Tasa de Cambio
- El wizard muestra la tasa actual del sistema
- Puede ajustarse manualmente si es necesario
- La tasa se aplicará a todos los componentes

### Paso 5: Agregar Componentes
1. Clic en **"Agregar Componente"**
2. Seleccionar producto
3. El sistema busca automáticamente la BoM
4. Ingresar cantidad
5. Ver desglose de materiales y operaciones
6. Marcar "Tendrá sub-componentes" si es agrupador
7. Clic en **"Agregar"**

### Paso 6: Agregar Sub-componentes (Recursivo)
Para cada componente que sea agrupador o mixto:
- Clic en botón **"Agregar Hijo"** del componente padre
- Repetir proceso de agregar componente
- Los sub-componentes heredan la tasa de cambio

### Paso 7: Guardar
- El wizard calcula totales automáticamente
- Clic en **"Guardar y Cerrar"**
- El precio de la línea se actualiza con: Costo + Margen

### Paso 8: Ver Detalle Visual
En la línea de venta, pestaña **"Detalle de Componentes"** muestra el HTML jerárquico completo.

## Ejemplo de Uso Real

**Producto:** Cojín Decorativo Premium 45x45cm

**Componentes:**
```
🛋️ Cojín Decorativo Premium
├─ 🧵 FUNDA EXTERIOR (BoM: tela + hilo + cremallera + operaciones)
├─ 🎨 BORDADO DECORATIVO (BoM: hilo dorado + operación bordado)
└─ 💨 RELLENO COMPLETO (Agrupador)
    ├─ 🧺 Funda Interior (BoM: tela cruda + hilo + costura)
    └─ 🪶 Relleno de Fibra (Producto comprado)
```

**Cálculo:**
- Costos en DOP se convierten a USD automáticamente
- Costo total = suma recursiva de todos los componentes
- Precio = Costo × (1 + Margen%)

## Campos Importantes

### sale.order
- `profit_margin`: Margen de utilidad global (%)

### sale.order.line
- `component_ids`: One2many a componentes
- `profit_margin`: Margen específico de línea (%)
- `has_custom_margin`: Flag de margen personalizado
- `total_cost_usd`: Costo calculado desde componentes
- `component_detail_html`: HTML visual jerárquico

### sale.order.line.component
- `parent_component_id`: Componente padre (recursivo)
- `child_ids`: Sub-componentes
- `bom_id`: Lista de Materiales
- `currency_rate`: Tasa DOP/USD usada
- `unit_cost_usd`: Costo unitario en USD
- `subtotal_usd`: Total incluyendo hijos

## Validaciones

- Cantidad > 0
- Tasa de cambio > 0
- Componente debe tener BoM O hijos O ambos
- No permite ciclos en jerarquía
- Warning si nivel > 5 (no bloqueante)
- Solo editable en estado borrador/enviado

## Próximas Fases (Roadmap)

1. **Creación automática de Proyecto** al confirmar orden
2. **Gestión de Compras** vinculada a proyecto
3. **Levantamiento Técnico** en sitio
4. **Órdenes de Manufactura** desde proyecto
5. **Reportes de Costos** con cuentas analíticas
6. **Facturación** vinculada a proyecto

## Soporte

**Desarrollado por:** XR Technology
**Sitio web:** https://xrtechnology.do
**Versión:** 17.0.1.0.0
**Licencia:** LGPL-3

---

© 2025 XR Technology - República Dominicana