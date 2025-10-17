# -*- coding: utf-8 -*-

from odoo import models, fields, api

class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        related='order_id.project_id',
        store=True,
        index=True,
        help='Proyecto heredado de la orden de compra'
    )

    @api.onchange('order_id', 'product_id')
    def _onchange_auto_analytic(self):
        """Asignar cuenta analítica automáticamente desde el proyecto"""
        if self.order_id and self.order_id.project_id:
            if self.order_id.project_id.analytic_account_id:
                # En Odoo 17 se usa analytic_distribution en vez de account_analytic_id
                self.analytic_distribution = {
                    str(self.order_id.project_id.analytic_account_id.id): 100
                }

    @api.model_create_multi
    def create(self, vals_list):
        """Al crear línea, asignar cuenta analítica del proyecto automáticamente"""
        lines = super().create(vals_list)

        for line in lines:
            if line.order_id.project_id and line.order_id.project_id.analytic_account_id:
                # En Odoo 17 se usa analytic_distribution
                line.analytic_distribution = {
                    str(line.order_id.project_id.analytic_account_id.id): 100
                }

        return lines

    def _prepare_stock_moves(self, picking):
        """Override para asignar project_id a los movimientos de inventario"""
        res = super()._prepare_stock_moves(picking)

        # Asignar project_id y location_dest_id a cada movimiento
        if self.order_id.project_id:
            for move_vals in res:
                move_vals['project_id'] = self.order_id.project_id.id
                if self.order_id.project_id.location_id:
                    move_vals['location_dest_id'] = self.order_id.project_id.location_id.id

        return res
