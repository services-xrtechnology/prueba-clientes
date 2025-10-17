# -*- coding: utf-8 -*-

from odoo import models, fields

class ResCompany(models.Model):
    _inherit = 'res.company'

    # Configuración de Proyectos
    warehouse_project_id = fields.Many2one(
        'stock.warehouse',
        string='Almacén para Proyectos',
        help='Almacén donde se crearán las ubicaciones de los proyectos de manufactura'
    )

    analytic_plan_id = fields.Many2one(
        'account.analytic.plan',
        string='Plan Analítico para Proyectos',
        help='Plan analítico usado para crear cuentas analíticas de proyectos automáticamente'
    )

    default_supplier_project_id = fields.Many2one(
        'res.partner',
        string='Proveedor por Defecto (Requisiciones)',
        help='Proveedor que se asignará por defecto al crear requisiciones de compra desde proyectos. El usuario puede cambiarlo después.'
    )
