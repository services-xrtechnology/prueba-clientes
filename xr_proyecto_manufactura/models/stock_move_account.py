# -*- coding: utf-8 -*-

from odoo import models

class StockMove(models.Model):
    _inherit = 'stock.move'

    def _prepare_account_move_line(self, qty, cost, credit_account_id, debit_account_id, svl_id, description):
        """
        Override para agregar distribución analítica del proyecto
        a los asientos contables de valoración de inventario
        """
        res = super()._prepare_account_move_line(qty, cost, credit_account_id, debit_account_id, svl_id, description)

        # Si el movimiento tiene proyecto, agregar distribución analítica a las líneas
        if self.project_id and self.project_id.analytic_account_id:
            analytic_distribution = {
                str(self.project_id.analytic_account_id.id): 100
            }

            # res es una lista de tuplas (0, 0, vals)
            for line_tuple in res:
                if line_tuple[0] == 0 and line_tuple[1] == 0:
                    line_vals = line_tuple[2]
                    line_vals['analytic_distribution'] = analytic_distribution

        return res
