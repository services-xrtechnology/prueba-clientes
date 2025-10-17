# -*- coding: utf-8 -*-

from odoo import models, fields

class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        related='move_id.project_id',
        store=True,
        index=True,
        help='Proyecto heredado del movimiento'
    )
