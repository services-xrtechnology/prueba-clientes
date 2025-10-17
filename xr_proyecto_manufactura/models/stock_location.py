# -*- coding: utf-8 -*-

from odoo import models, fields

class StockLocation(models.Model):
    _inherit = 'stock.location'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        index=True,
        help='Si esta ubicación está asignada a un proyecto, solo se puede usar '
             'inventario de aquí para movimientos del mismo proyecto'
    )
