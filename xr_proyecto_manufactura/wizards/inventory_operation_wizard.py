# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class InventoryOperationWizard(models.TransientModel):
    _name = 'inventory.operation.wizard'
    _description = 'Asistente de Gestión de Inventario del Proyecto'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        required=True,
        readonly=True
    )

    operation_type = fields.Selection([
        ('outgoing', 'Salida de Inventario'),
        ('internal', 'Transferencia Interna')
    ], string='Tipo de Operación', default='outgoing', required=True)

    def action_create_operation(self):
        """Crear operación de inventario según el tipo seleccionado"""
        self.ensure_one()

        if self.operation_type == 'outgoing':
            return self._create_outgoing_picking()
        elif self.operation_type == 'internal':
            return self._create_internal_picking()

    def _create_outgoing_picking(self):
        """Crear operación de salida de inventario"""
        # Buscar el tipo de operación de entrega del almacén
        picking_type = self.env['stock.picking.type'].search([
            ('code', '=', 'outgoing'),
            ('warehouse_id', '=', self.project_id.warehouse_id.id)
        ], limit=1)

        if not picking_type:
            raise UserError(_('No se encontró un tipo de operación de entrega configurado.'))

        # Obtener ubicación destino por defecto (Partners/Customers)
        location_dest = picking_type.default_location_dest_id
        if not location_dest:
            # Buscar ubicación de clientes
            location_dest = self.env['stock.location'].search([
                ('usage', '=', 'customer')
            ], limit=1)

        if not location_dest:
            raise UserError(_('No se encontró una ubicación de destino para salidas.'))

        # Crear picking de salida
        picking = self.env['stock.picking'].create({
            'picking_type_id': picking_type.id,
            'project_id': self.project_id.id,
            'location_id': self.project_id.location_id.id,
            'location_dest_id': location_dest.id,
            'origin': f"{self.project_id.project_code}",
            'company_id': self.env.company.id,
        })

        # Abrir formulario del picking creado
        return {
            'name': _('Salida de Inventario - %s') % self.project_id.project_code,
            'type': 'ir.actions.act_window',
            'res_model': 'stock.picking',
            'res_id': picking.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def _show_incoming_pickings(self):
        """Mostrar lista de recepciones en borrador del proyecto"""
        # Buscar recepciones en borrador
        incoming_pickings = self.env['stock.picking'].search([
            ('project_id', '=', self.project_id.id),
            ('picking_type_code', '=', 'incoming'),
            ('state', '=', 'assigned')  # Listas para recibir
        ])

        if not incoming_pickings:
            raise UserError(
                _('No hay recepciones pendientes para este proyecto.\n\n'
                  'Las recepciones se generan automáticamente al confirmar órdenes de compra.\n'
                  'Crea una requisición de compra primero.')
            )

        # Abrir lista de recepciones pendientes
        return {
            'name': _('Recepciones Pendientes - %s') % self.project_id.project_code,
            'type': 'ir.actions.act_window',
            'res_model': 'stock.picking',
            'domain': [('id', 'in', incoming_pickings.ids)],
            'view_mode': 'tree,form',
            'target': 'current',
            'context': {'search_default_ready': 1}
        }

    def _create_internal_picking(self):
        """Crear transferencia interna"""
        # Buscar el tipo de operación de transferencia interna
        picking_type = self.env['stock.picking.type'].search([
            ('code', '=', 'internal'),
            ('warehouse_id', '=', self.project_id.warehouse_id.id)
        ], limit=1)

        if not picking_type:
            raise UserError(_('No se encontró un tipo de operación de transferencia interna configurado.'))

        # Crear picking de transferencia
        picking = self.env['stock.picking'].create({
            'picking_type_id': picking_type.id,
            'project_id': self.project_id.id,
            'location_id': self.project_id.location_id.id,  # Origen = ubicación del proyecto
            'location_dest_id': picking_type.default_location_dest_id.id,
            'origin': f"{self.project_id.project_code}",
            'company_id': self.env.company.id,
        })

        # Abrir formulario del picking creado
        return {
            'name': _('Transferencia Interna - %s') % self.project_id.project_code,
            'type': 'ir.actions.act_window',
            'res_model': 'stock.picking',
            'res_id': picking.id,
            'view_mode': 'form',
            'target': 'current',
        }
