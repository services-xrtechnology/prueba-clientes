# -*- coding: utf-8 -*-

from odoo import models, fields

class StockQuant(models.Model):
    _inherit = 'stock.quant'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        related='location_id.project_id',
        store=True,
        index=True,
        help='Proyecto de la ubicación donde está el inventario'
    )
