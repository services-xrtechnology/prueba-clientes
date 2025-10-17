# -*- coding: utf-8 -*-
{
    'name': 'XR Proyecto Manufactura - Sistema Completo',
    'version': '17.0.2.0.0',
    'category': 'Sales/Manufacturing/Project',
    'summary': 'Sistema integral de gestión de proyectos de manufactura customizada',
    'description': """
        Módulo completo para proyectos de manufactura customizada.

        FASE 1 - Cotizador:
        - Componentes anidados recursivos
        - Cálculo automático de costos desde BoM
        - Conversión multimoneda DOP → USD
        - Gestión de márgenes de utilidad
        - Imágenes en líneas de cotización

        FASE 2 - Hub de Proyecto:
        - Creación automática de proyecto al confirmar orden de venta
        - Código secuencial PROY-XXXX
        - Cuenta analítica automática para tracking financiero
        - Ubicación de almacén dedicada por proyecto
        - Trazabilidad completa en todos los módulos
        - Validaciones de seguridad en movimientos de inventario
        - Empleado responsable en salidas de almacén

        Ideal para empresas de manufactura customizada (cortinas, muebles, tapicería)
        que requieren control total de costos y trazabilidad por proyecto.
    """,
    'author': 'XR Technology',
    'website': 'https://xrtechnology.do',
    'license': 'LGPL-3',
    'depends': [
        'sale_management',  # Órdenes de venta
        'mrp',              # BoM y operaciones de manufactura
        'account',          # Multimoneda y conversiones
        'project',          # Gestión de proyectos
        'sale_project',     # Vinculación ventas-proyecto (define sale_order_id en project)
        'stock',            # Inventario y almacén
        'stock_account',    # Valoración de inventario
        'purchase',         # Órdenes de compra
        'purchase_stock',   # Integración compras-inventario
        'hr',               # Empleados (para recepción de materiales)
        'analytic',         # Contabilidad analítica
    ],
    'data': [
        # Seguridad
        'security/ir.model.access.csv',

        # Datos base
        'data/project_sequence.xml',

        # Vistas - Configuración
        'views/res_company_views.xml',

        # Vistas - Proyecto
        'views/project_project_views.xml',

        # Vistas - Ventas (Fase 1)
        'views/sale_order_views.xml',
        'views/sale_order_line_form.xml',
        'views/sale_order_line_views.xml',
        'views/sale_order_line_component_views.xml',
        'views/sale_advance_payment_views.xml',

        # Vistas - Inventario
        'views/stock_picking_views.xml',
        'views/stock_move_views.xml',
        'views/stock_move_line_views.xml',
        'views/stock_quant_views.xml',
        # 'views/stock_valuation_layer_views.xml',  # Vista comentada hasta que se necesite

        # Vistas - Compras
        'views/purchase_order_views.xml',

        # Vistas - Contabilidad
        'views/account_move_views.xml',
        'views/account_payment_views.xml',

        # Vistas - Manufactura
        'views/mrp_production_views.xml',

        # Wizards
        'wizards/sale_order_component_wizard_views.xml',
        'wizards/export_components_excel_wizard_views.xml',
        'wizards/demo_data_wizard_views.xml',
        'wizards/purchase_explosion_wizard_views.xml',
        'wizards/inventory_operation_wizard_views.xml',
        'wizards/manufacturing_wizard_views.xml',
        'wizards/sale_order_version_wizard_views.xml',

        # Reportes
        'report/sale_order_report_templates.xml',
    ],
    'external_dependencies': {
        'python': ['xlsxwriter'],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}