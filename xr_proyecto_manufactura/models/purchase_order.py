# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        index=True,
        tracking=True,
        help='Proyecto al que pertenece esta orden de compra'
    )

    has_default_supplier = fields.Boolean(
        string='Tiene Proveedor por Defecto',
        compute='_compute_has_default_supplier',
        store=False,
        help='Indica si esta OC tiene el proveedor por defecto de la compañía'
    )

    @api.depends('partner_id', 'company_id')
    def _compute_has_default_supplier(self):
        """Verificar si el proveedor es el por defecto de la configuración"""
        for order in self:
            default_supplier = order.company_id.default_supplier_project_id
            order.has_default_supplier = (
                default_supplier and
                order.partner_id and
                order.partner_id.id == default_supplier.id
            )

    @api.constrains('partner_id', 'state')
    def _check_partner_not_default(self):
        """Validar que no se confirme con el proveedor por defecto"""
        for order in self:
            if order.state not in ['draft', 'cancel']:
                default_supplier = order.company_id.default_supplier_project_id
                if default_supplier and order.partner_id.id == default_supplier.id:
                    raise UserError(
                        _('⚠️ No puedes confirmar esta orden de compra!\n\n'
                          'El proveedor "%s" es el proveedor por defecto del sistema.\n'
                          'Debes cambiar el proveedor a uno real antes de confirmar.') % order.partner_id.name
                    )

    @api.onchange('project_id')
    def _onchange_project_id(self):
        """
        Al asignar proyecto:
        1. Propagar project_id a líneas y pickings
        2. Asignar cuenta analítica
        3. Configurar ubicación destino
        """
        if self.project_id:
            # Propagar a líneas
            for line in self.order_line:
                line.project_id = self.project_id
                # Asignar cuenta analítica (Odoo 17 usa analytic_distribution)
                if self.project_id.analytic_account_id:
                    line.analytic_distribution = {
                        str(self.project_id.analytic_account_id.id): 100
                    }

            # Propagar a pickings
            for picking in self.picking_ids:
                picking.project_id = self.project_id
                # Configurar ubicación destino = ubicación del proyecto
                if self.project_id.location_id:
                    picking.location_dest_id = self.project_id.location_id.id

    @api.model_create_multi
    def create(self, vals_list):
        """Al crear OC con proyecto, configurar automáticamente ubicación y cuenta analítica"""
        orders = super().create(vals_list)

        for order in orders:
            if order.project_id:
                # Asignar cuenta analítica a las líneas (Odoo 17 usa analytic_distribution)
                if order.project_id.analytic_account_id:
                    for line in order.order_line:
                        line.analytic_distribution = {
                            str(order.project_id.analytic_account_id.id): 100
                        }

                # Configurar ubicación destino en pickings
                if order.project_id.location_id:
                    for picking in order.picking_ids:
                        picking.location_dest_id = order.project_id.location_id.id
                        for move in picking.move_ids_without_package:
                            move.location_dest_id = order.project_id.location_id.id

        return orders

    def _create_picking(self):
        """Override para asegurar que movimientos tengan project_id"""
        res = super()._create_picking()

        # Después de crear pickings, buscarlos y actualizarlos
        if self.project_id:
            # Buscar pickings recién creados de esta orden
            pickings = self.env['stock.picking'].search([
                ('purchase_id', '=', self.id),
                ('state', '=', 'assigned')  # Recién creados
            ])

            for picking in pickings:
                # Actualizar picking
                picking.write({
                    'project_id': self.project_id.id,
                    'location_dest_id': self.project_id.location_id.id if self.project_id.location_id else picking.location_dest_id,
                })

                # Actualizar movimientos
                for move in picking.move_ids:
                    if not move.project_id:  # Solo si no tiene proyecto ya
                        move.write({
                            'project_id': self.project_id.id,
                            'location_dest_id': self.project_id.location_id.id if self.project_id.location_id else move.location_dest_id,
                        })

        return res

    def action_load_materials_from_sale(self):
        """Abrir wizard para cargar materiales desde orden de venta del proyecto"""
        self.ensure_one()

        if not self.project_id:
            raise UserError(_('Esta orden de compra no tiene un proyecto asignado.'))

        if not self.project_id.sale_order_id:
            raise UserError(_('El proyecto no tiene una orden de venta asociada.'))

        return {
            'name': _('Cargar Materiales - %s') % self.project_id.project_code,
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.explosion.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_project_id': self.project_id.id,
                'default_purchase_order_id': self.id,  # Pasar la OC actual al wizard
            }
        }
