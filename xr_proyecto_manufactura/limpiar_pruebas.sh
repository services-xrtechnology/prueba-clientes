#!/bin/bash
# ============================================
# SCRIPT RÁPIDO DE LIMPIEZA PARA PRUEBAS
# ============================================
# Uso: ./limpiar_pruebas.sh
# ============================================

echo "🧹 Iniciando limpieza de datos de prueba..."

docker exec postgres_cliente_desarrollo_17_prueba psql -U odoo -d escar << 'EOF'
BEGIN;

-- Movimientos y recepciones
DELETE FROM stock_move_line;
DELETE FROM stock_move;
DELETE FROM stock_picking;
DELETE FROM stock_quant WHERE location_id IN (SELECT id FROM stock_location WHERE project_id IS NOT NULL);

-- Compras
DELETE FROM purchase_order_line;
DELETE FROM purchase_order;

-- Facturas y contabilidad
DELETE FROM account_move_line WHERE move_id IN (SELECT id FROM account_move WHERE move_type IN ('out_invoice', 'in_invoice', 'out_refund', 'in_refund'));
DELETE FROM account_move WHERE move_type IN ('out_invoice', 'in_invoice', 'out_refund', 'in_refund');

-- Pagos
DELETE FROM account_payment;

-- Manufactura
DELETE FROM mrp_workorder;
DELETE FROM mrp_production;

-- Componentes y ventas
DELETE FROM sale_order_line_component;
DELETE FROM sale_order_line;
DELETE FROM sale_order;

-- Ubicaciones de proyectos
DELETE FROM stock_location WHERE project_id IS NOT NULL;

-- Cuentas analíticas de proyectos
DELETE FROM account_analytic_account WHERE code LIKE 'PROY-%';

-- Proyectos
DELETE FROM project_project WHERE project_code LIKE 'PROY-%';

-- Resetear secuencias
UPDATE ir_sequence SET number_next = 1 WHERE code = 'project.project.code';
UPDATE ir_sequence SET number_next = 1 WHERE code = 'sale.order';
UPDATE ir_sequence SET number_next = 1 WHERE code = 'purchase.order';

COMMIT;

SELECT '✅ Limpieza completada!' as resultado;
EOF

echo ""
echo "✅ Datos de prueba eliminados"
echo "🔄 Secuencias reseteadas a 1"
echo ""
echo "Ahora puedes:"
echo "  1. Crear nueva orden de venta → Confirmar → Se crea PROY-0001"
echo "  2. Crear requisición → Cargar materiales → Confirmar"
echo ""
