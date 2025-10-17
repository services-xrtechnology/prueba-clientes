# -*- coding: utf-8 -*-

from odoo import models, fields

class StockValuationLayer(models.Model):
    _inherit = 'stock.valuation.layer'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        related='stock_move_id.project_id',
        store=True,
        index=True,
        help='Proyecto heredado del movimiento de inventario'
    )
