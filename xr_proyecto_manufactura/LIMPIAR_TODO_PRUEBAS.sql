-- ============================================
-- SCRIPT DE LIMPIEZA COMPLETA PARA PRUEBAS
-- ============================================
-- ADVERTENCIA: Esto borra TODOS los datos de prueba
-- Solo usar en base de datos de desarrollo
-- ============================================

BEGIN;

-- 1. ELIMINAR MOVIMIENTOS DE INVENTARIO Y RECEPCIONES
DELETE FROM stock_move_line WHERE id > 0;
DELETE FROM stock_move WHERE id > 0;
DELETE FROM stock_picking WHERE id > 0;
DELETE FROM stock_quant WHERE id > 0;

-- 2. ELIMINAR ÓRDENES DE COMPRA Y SUS LÍNEAS
DELETE FROM purchase_order_line WHERE id > 0;
DELETE FROM purchase_order WHERE id > 0;

-- 3. ELIMINAR FACTURAS Y APUNTES CONTABLES
DELETE FROM account_move_line WHERE id > 0;
DELETE FROM account_move WHERE id > 0;

-- 4. ELIMINAR PAGOS
DELETE FROM account_payment WHERE id > 0;

-- 5. ELIMINAR ÓRDENES DE MANUFACTURA
DELETE FROM mrp_workorder WHERE id > 0;
DELETE FROM mrp_production WHERE id > 0;

-- 6. ELIMINAR COMPONENTES DE VENTAS
DELETE FROM sale_order_line_component WHERE id > 0;

-- 7. ELIMINAR LÍNEAS DE VENTA
DELETE FROM sale_order_line WHERE id > 0;

-- 8. ELIMINAR ÓRDENES DE VENTA
DELETE FROM sale_order WHERE id > 0;

-- 9. ELIMINAR UBICACIONES DE PROYECTOS (solo las que tienen project_id)
DELETE FROM stock_location WHERE project_id IS NOT NULL;

-- 10. ELIMINAR CUENTAS ANALÍTICAS DE PROYECTOS (código empieza con PROY-)
DELETE FROM account_analytic_account WHERE code LIKE 'PROY-%';

-- 11. ELIMINAR PROYECTOS
DELETE FROM project_project WHERE project_code LIKE 'PROY-%';

-- 12. RESETEAR SECUENCIAS
UPDATE ir_sequence SET number_next = 1 WHERE code = 'project.project.code';
UPDATE ir_sequence SET number_next = 1 WHERE code = 'sale.order';
UPDATE ir_sequence SET number_next = 1 WHERE code = 'purchase.order';
UPDATE ir_sequence SET number_next = 1 WHERE code = 'stock.picking';

COMMIT;

-- ============================================
-- LIMPIEZA COMPLETA
-- ============================================
-- Ejecuta este script con:
-- docker exec postgres_cliente_desarrollo_17_prueba psql -U odoo -d escar -f /ruta/al/script.sql
-- ============================================
