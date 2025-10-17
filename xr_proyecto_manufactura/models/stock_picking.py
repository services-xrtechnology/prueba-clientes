# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError

class StockPicking(models.Model):
    _inherit = 'stock.picking'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        index=True,
        tracking=True,
        help='Proyecto al que pertenece este movimiento de inventario'
    )

    employee_receiver_id = fields.Many2one(
        'hr.employee',
        string='Empleado que Recibe',
        help='Empleado responsable que recibe el material en salidas de almacén',
        tracking=True
    )

    is_internal_transfer = fields.Boolean(
        compute='_compute_is_internal_transfer',
        store=True,
        string='Es Transferencia Interna'
    )

    picking_type_code = fields.Selection(
        related='picking_type_id.code',
        store=True,
        string='Código Tipo',
        help='Código del tipo de operación (incoming, outgoing, internal)'
    )

    @api.depends('picking_type_id', 'picking_type_code')
    def _compute_is_internal_transfer(self):
        """Detectar si es una transferencia interna"""
        for picking in self:
            picking.is_internal_transfer = picking.picking_type_code == 'internal'

    @api.onchange('project_id')
    def _onchange_project_id(self):
        """
        Al asignar proyecto:
        1. Propagar project_id a los movimientos
        2. Configurar ubicaciones según el tipo de operación
        """
        if self.project_id:
            # Propagar a movimientos
            for move in self.move_ids_without_package:
                move.project_id = self.project_id

            # Configurar ubicaciones según tipo de operación
            if self.project_id.location_id:
                if self.picking_type_code == 'incoming':
                    # ENTRADAS: Destino = ubicación del proyecto
                    self.location_dest_id = self.project_id.location_id
                    for move in self.move_ids_without_package:
                        move.location_dest_id = self.project_id.location_id

                elif self.picking_type_code == 'outgoing':
                    # SALIDAS: Origen = ubicación del proyecto
                    self.location_id = self.project_id.location_id
                    for move in self.move_ids_without_package:
                        move.location_id = self.project_id.location_id

                elif self.picking_type_code == 'internal':
                    # TRANSFERENCIAS: Usuario decide origen/destino
                    # Pero sugerimos origen = ubicación del proyecto
                    if not self.location_id or self.location_id == self.picking_type_id.default_location_src_id:
                        self.location_id = self.project_id.location_id
                        for move in self.move_ids_without_package:
                            move.location_id = self.project_id.location_id

    def write(self, vals):
        """Al modificar proyecto, actualizar movimientos y ubicaciones"""
        res = super().write(vals)

        # Si se modificó el proyecto, actualizar movimientos
        if 'project_id' in vals and vals['project_id']:
            for picking in self:
                if picking.project_id and picking.project_id.location_id:
                    # Actualizar ubicaciones del picking (sin llamar write para evitar loop)
                    if picking.picking_type_code == 'incoming':
                        super(StockPicking, picking).write({'location_dest_id': picking.project_id.location_id.id})
                    elif picking.picking_type_code == 'outgoing':
                        super(StockPicking, picking).write({'location_id': picking.project_id.location_id.id})

                    # Actualizar TODOS los movimientos
                    for move in picking.move_ids:
                        move_vals = {'project_id': picking.project_id.id}
                        if picking.picking_type_code == 'incoming':
                            move_vals['location_dest_id'] = picking.project_id.location_id.id
                        elif picking.picking_type_code == 'outgoing':
                            move_vals['location_id'] = picking.project_id.location_id.id
                        elif picking.picking_type_code == 'internal':
                            move_vals['location_id'] = picking.project_id.location_id.id
                        move.write(move_vals)

        return res

    @api.constrains('employee_receiver_id', 'project_id', 'state')
    def _check_employee_receiver(self):
        """Validar que salidas internas con proyecto tengan empleado asignado"""
        for picking in self:
            if (picking.picking_type_code == 'internal' and
                picking.project_id and
                picking.state == 'done' and
                not picking.employee_receiver_id):
                raise ValidationError(
                    f"⚠️ Debes asignar un Empleado que Recibe antes de validar "
                    f"esta transferencia del proyecto {picking.project_id.name}"
                )
