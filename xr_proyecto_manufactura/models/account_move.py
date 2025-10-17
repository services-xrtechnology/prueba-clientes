# -*- coding: utf-8 -*-

from odoo import models, fields, api

class AccountMove(models.Model):
    _inherit = 'account.move'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        index=True,
        tracking=True,
        help='Proyecto al que pertenece esta factura/asiento'
    )

    @api.onchange('project_id')
    def _onchange_project_id(self):
        """Propagar project_id a las líneas del asiento"""
        if self.project_id:
            for line in self.invoice_line_ids:  # Solo líneas de factura (no líneas de impuestos/totales)
                line.project_id = self.project_id
                # También asignar distribución analítica
                if self.project_id.analytic_account_id:
                    line.analytic_distribution = {
                        str(self.project_id.analytic_account_id.id): 100
                    }

    @api.model_create_multi
    def create(self, vals_list):
        """Al crear factura/asiento, propagar proyecto a líneas"""
        moves = super().create(vals_list)

        for move in moves:
            if move.project_id:
                for line in move.invoice_line_ids:  # Solo líneas de factura
                    if not line.project_id:
                        line.write({
                            'project_id': move.project_id.id,
                            'analytic_distribution': {
                                str(move.project_id.analytic_account_id.id): 100
                            } if move.project_id.analytic_account_id else False
                        })

        return moves

    def write(self, vals):
        """Al modificar proyecto, propagar a líneas"""
        res = super().write(vals)

        if 'project_id' in vals:
            for move in self:
                if move.project_id:
                    for line in move.invoice_line_ids:  # Solo líneas de factura
                        line.write({
                            'project_id': move.project_id.id,
                            'analytic_distribution': {
                                str(move.project_id.analytic_account_id.id): 100
                            } if move.project_id.analytic_account_id else False
                        })

        return res
