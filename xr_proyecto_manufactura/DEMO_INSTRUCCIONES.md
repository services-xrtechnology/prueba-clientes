# 🎯 INSTRUCCIONES PARA DATOS DEMO

## ✅ Módulo ya Instalado

El módulo **XR Proyecto Manufactura - Cotizador** ya está instalado en tu sistema.

---

## 🚀 CARGAR DATOS DE DEMOSTRACIÓN

### Opción 1: Desde el Menú (MÁS FÁCIL)

1. Ve a **Ventas → 🎯 Cargar Datos Demo** (al final del menú)
2. Se abre el wizard con 3 opciones:
   - **Cojines Decorativos** (ejemplo completo con jerarquía)
   - **Cortinas Blackout** (ejemplo básico)
   - **Demo Completo** (ambos + clientes + cotización) ⭐ **RECOMENDADO**

3. Deja todas las opciones marcadas:
   - ✅ Crear Listas de Materiales (BoMs)
   - ✅ Crear Centros de Trabajo
   - ✅ Crear Clientes de Ejemplo
   - ✅ Crear Cotización de Ejemplo

4. Clic en **🚀 Cargar Datos Demo**

5. Espera unos segundos...

6. ¡Listo! Te redirige automáticamente a la cotización demo

---

## 📋 QUÉ SE CREA

### 🏭 Centros de Trabajo (5)
- Centro de Corte (200 DOP/hora)
- Centro de Costura (200 DOP/hora)
- Centro de Bordado (250 DOP/hora)
- Centro de Tapizado (250 DOP/hora)
- Centro de Instalación (250 DOP/hora)

### 📦 Productos - Ejemplo Cojines

**Materias Primas:**
- DEMO - Tela Decorativa Premium (680 DOP/metro)
- DEMO - Tela Cruda (180 DOP/metro)
- DEMO - Hilo de Coser (45 DOP/unidad)
- DEMO - Hilo Bordado Dorado (120 DOP/unidad)
- DEMO - Cremallera Invisible 40cm (35 DOP/unidad)
- DEMO - Relleno Fibra Premium (120 DOP/unidad)

**Componentes con BoM:**
- 🧵 DEMO - Funda Exterior Cojín
  - Materiales: Tela decorativa + Hilo + Cremallera
  - Operaciones: Corte (0.2h) + Costura (0.5h)

- 🧺 DEMO - Funda Interior Cojín
  - Materiales: Tela cruda + Hilo
  - Operaciones: Costura básica (0.3h)

- 🎨 DEMO - Bordado Decorativo
  - Materiales: Hilo bordado dorado
  - Operaciones: Bordado a máquina (0.8h)

- 🪶 DEMO - Relleno Fibra Premium
  - Producto comprado (sin BoM)

**Producto Final:**
- 🛋️ DEMO - Cojín Decorativo Premium 45x45cm

### 📦 Productos - Ejemplo Cortinas

- DEMO - Tela Blackout (450 DOP/metro)
- DEMO - Riel Aluminio (380 DOP/metro)
- DEMO - Ganchos Plásticos (8 DOP/unidad)
- DEMO - Cortina Blackout 2.5m (con BoM completa)

### 👥 Clientes

- 🏨 DEMO - Hotel Caribe Imperial
- 🏖️ DEMO - Punta Cana Resort & Spa

### 📝 Cotización Demo

**DEMO-SO###** - Cotización para Hotel Caribe Imperial
- Producto: Cojín Decorativo Premium 45x45cm
- Cantidad: 20 unidades
- Margen: 45%
- **Componentes ya configurados:**
  ```
  🛋️ Cojín Decorativo Premium
  ├─ 🧵 Funda Exterior
  ├─ 🎨 Bordado Decorativo
  └─ 💨 Relleno Completo (Agrupador)
      ├─ 🧺 Funda Interior
      └─ 🪶 Relleno Fibra
  ```
- Costos calculados automáticamente
- HTML visual generado
- Precio total: ~$566 USD (puede variar según tasa de cambio)

---

## 🎬 DEMO PARA EL CLIENTE - GUION

### 1. Mostrar Productos y BoMs (3 minutos)

**Ve a:** Fabricación → Productos → Productos

**Filtrar:** "DEMO"

**Mostrar:**
- "Mira, aquí tenemos los productos que fabricas"
- Abrir **DEMO - Funda Exterior Cojín**
- Ir a pestaña **Lista de Materiales**
- "Ves aquí todos los materiales que necesitas: tela, hilo, cremallera"
- Mostrar operaciones: "Y aquí el tiempo que toma cada proceso"
- **Costo se calcula automáticamente desde aquí**

### 2. Abrir la Cotización Demo (2 minutos)

**Ve a:** Ventas → Órdenes → Cotizaciones

**Buscar:** "DEMO"

**Abrir:** DEMO-SO###

**Mostrar:**
- "Esta es una cotización para 20 cojines decorativos"
- "Mira el margen de utilidad: 45% global"
- Expandir la línea de venta

### 3. Ver Detalle HTML (3 minutos)

**En la línea:**
- Ir a pestaña **"Detalle de Componentes"**
- **"¡Mira esto!"** 🤩
- Mostrar estructura jerárquica visual
- "Aquí ves todo el desglose:"
  - Costo total: $XXX USD
  - Margen: 45%
  - Precio venta: $XXX USD
- Navegar por componentes
- "Cada componente muestra materiales + mano de obra"
- "Todo en DOP se convierte a USD automáticamente"

### 4. Editar Componentes (5 minutos)

**Clic en:** **"Gestionar Componentes"** (botón azul)

**Mostrar wizard:**
- "Aquí está la calculadora de precios"
- Tasa de cambio actual (puede editarse)
- Lista de componentes ya creados
- "Puedo agregar más componentes si quiero"

**Clic en:** **"➕ Agregar Componente"**
- Seleccionar un producto
- "Mira cómo busca automáticamente la lista de materiales"
- Mostrar tabs:
  - 📦 Materiales de BoM
  - 👷 Operaciones de BoM
- "Todo se calcula en tiempo real"
- Cancelar (no agregar realmente)

**Volver al wizard principal:**
- "Así de fácil se construye una cotización compleja"
- Cerrar wizard

### 5. Cambiar Margen (2 minutos)

**En el formulario de línea:**
- Cambiar **"Margen de Utilidad (%)"** de 45% a 60%
- "Mira cómo el precio se recalcula automáticamente"
- El HTML se actualiza también
- Volver a 45%

### 6. Confirmar y Mostrar Solo Lectura (1 minuto)

**Clic en:** **"Confirmar"**
- "Una vez confirmada, los componentes quedan bloqueados"
- El botón "Gestionar Componentes" desaparece
- Solo puedes ver con **"Ver Componentes"**

### 7. Cierre (1 minuto)

**Resumen:**
- ✅ Cálculo automático de costos desde BoM
- ✅ Componentes anidados sin límite
- ✅ Conversión DOP → USD automática
- ✅ Márgenes globales o por línea
- ✅ Visualización profesional para imprimir
- ✅ Todo integrado con ventas y manufactura

**Próximos pasos:**
- Fase 2: Proyectos automáticos
- Fase 3: Compras vinculadas
- Fase 4: Órdenes de manufactura
- Fase 5: Trazabilidad de costos

---

## 🧹 LIMPIAR DATOS DEMO

Si quieres eliminar los datos demo después:

1. Ve a **Fabricación → Productos → Productos**
2. Busca: "DEMO"
3. Selecciona todos (checkbox)
4. Acción → Eliminar

5. Ve a **Fabricación → Configuración → Centros de Trabajo**
6. Elimina los centros con "DEMO"

7. Ve a **Ventas → Órdenes → Cotizaciones**
8. Elimina las que empiecen con "DEMO-"

9. Ve a **Contactos**
10. Elimina "DEMO - Hotel..." y "DEMO - Punta Cana..."

---

## ⚡ TIPS PARA LA DEMO

✅ **Practica el guion antes** de mostrárselo al cliente
✅ **Enfatiza el HTML visual** - es lo más impresionante
✅ **Muestra la facilidad** de agregar componentes
✅ **Explica el valor**: "Esto antes lo hacías en Excel manualmente"
✅ **Habla de las próximas fases** para generar interés
✅ **Ten la tasa de cambio actual** lista por si preguntan
✅ **Prepara respuestas** sobre:
  - ¿Cuántos niveles de componentes?
  - ¿Funciona offline?
  - ¿Puedo importar mis productos existentes?
  - ¿Cuánto tiempo toma la implementación?

---

## 🆘 SOPORTE

Si algo no funciona:
1. Verifica que el módulo `mrp` esté instalado
2. Verifica que tengas permisos de Manager de Ventas
3. Revisa que la moneda de la compañía sea DOP
4. Revisa que exista la moneda USD en el sistema

**Contacto:** XR Technology - República Dominicana

---

¡Éxito con la demo! 🚀