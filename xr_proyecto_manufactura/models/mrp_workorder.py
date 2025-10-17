# -*- coding: utf-8 -*-

from odoo import models, fields

class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        related='production_id.project_id',
        store=True,
        index=True,
        help='Proyecto heredado de la orden de manufactura'
    )
