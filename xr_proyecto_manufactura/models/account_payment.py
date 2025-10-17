# -*- coding: utf-8 -*-

from odoo import models, fields

class AccountPayment(models.Model):
    _inherit = 'account.payment'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        index=True,
        tracking=True,
        help='Proyecto al que pertenece este pago'
    )
