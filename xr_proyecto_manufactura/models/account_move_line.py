# -*- coding: utf-8 -*-

from odoo import models, fields

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        index=True,
        help='Proyecto al que pertenece este apunte contable'
    )
