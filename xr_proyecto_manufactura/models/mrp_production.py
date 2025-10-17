# -*- coding: utf-8 -*-

from odoo import models, fields, api

class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        index=True,
        tracking=True,
        copy=False,
        help='Proyecto al que pertenece esta orden de manufactura'
    )

    @api.onchange('project_id')
    def _onchange_project_id(self):
        """
        Al asignar proyecto:
        1. Propagar a movimientos y órdenes de trabajo
        2. NO forzar ubicaciones (dejar que Odoo maneje según pasos configurados)
        """
        if self.project_id:
            # Propagar a movimientos
            for move in self.move_raw_ids | self.move_finished_ids:
                move.project_id = self.project_id.id

            # Propagar a órdenes de trabajo
            for workorder in self.workorder_ids:
                workorder.project_id = self.project_id.id

    @api.model_create_multi
    def create(self, vals_list):
        """Al crear orden de manufactura, asignar proyecto y cuenta analítica"""
        productions = super().create(vals_list)

        for production in productions:
            if production.project_id:
                update_vals = {}

                # Asignar distribución analítica si existe (Odoo 17 usa analytic_distribution)
                if production.project_id.analytic_account_id:
                    update_vals['analytic_distribution'] = {
                        str(production.project_id.analytic_account_id.id): 100
                    }

                if update_vals:
                    super(MrpProduction, production).write(update_vals)

                # Solo propagar proyecto a movimientos, NO forzar ubicaciones
                for move in production.move_raw_ids | production.move_finished_ids:
                    if not move.project_id:
                        move.write({'project_id': production.project_id.id})

        return productions

    def action_confirm(self):
        """
        Override para modificar pickings de recolección en 2/3 pasos
        cuando la MO tiene proyecto asignado
        """
        res = super().action_confirm()

        for production in self:
            if production.project_id and production.project_id.location_id:
                # Buscar picking de recolección (Pick Components)
                pick_picking = production.picking_ids.filtered(
                    lambda p: p.picking_type_id == production.warehouse_id.pbm_type_id
                )

                if pick_picking:
                    # MODIFICAR picking de recolección para usar ubicación del proyecto
                    pick_picking.write({
                        'project_id': production.project_id.id,
                        'location_id': production.project_id.location_id.id,  # Recolectar de PROY-XXXX
                    })

                    # Actualizar movimientos del picking
                    for move in pick_picking.move_ids:
                        move.write({
                            'project_id': production.project_id.id,
                            'location_id': production.project_id.location_id.id,
                        })

                # Asignar proyecto a TODOS los pickings (incluyendo almacenamiento en 3 pasos)
                for picking in production.picking_ids:
                    if not picking.project_id:
                        picking.write({'project_id': production.project_id.id})

        return res

    def button_mark_done(self):
        """
        Override para modificar destino de productos terminados
        cuando la MO tiene proyecto asignado
        """
        # Antes de marcar como hecho, modificar destino si hay proyecto
        for production in self:
            if production.project_id and production.project_id.location_id:
                # Modificar destino del producto terminado a ubicación del proyecto
                for move in production.move_finished_ids.filtered(lambda m: m.product_id == production.product_id):
                    move.write({
                        'location_dest_id': production.project_id.location_id.id,
                        'project_id': production.project_id.id,
                    })

        return super().button_mark_done()
