# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError

class StockMove(models.Model):
    _inherit = 'stock.move'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        index=True,
        help='Proyecto al que pertenece este movimiento'
    )

    @api.model_create_multi
    def create(self, vals_list):
        """Al crear movimiento, heredar proyecto del picking automáticamente"""
        moves = super().create(vals_list)

        for move in moves:
            # Si el picking tiene proyecto, heredarlo al movimiento
            if move.picking_id and move.picking_id.project_id and not move.project_id:
                update_vals = {'project_id': move.picking_id.project_id.id}

                # También heredar ubicaciones correctas según tipo de operación
                if move.picking_id.project_id.location_id:
                    if move.picking_id.picking_type_code == 'incoming':
                        update_vals['location_dest_id'] = move.picking_id.project_id.location_id.id
                    elif move.picking_id.picking_type_code == 'outgoing':
                        update_vals['location_id'] = move.picking_id.project_id.location_id.id
                    elif move.picking_id.picking_type_code == 'internal':
                        # En transferencias internas, solo sugerir origen
                        if not move.location_id:
                            update_vals['location_id'] = move.picking_id.project_id.location_id.id

                # Actualizar el movimiento
                super(StockMove, move).write(update_vals)

        return moves

    @api.constrains('location_id', 'location_dest_id', 'project_id', 'state')
    def _check_project_location_access(self):
        """
        Validar que:
        1. Si sacas de una ubicación con proyecto, el movimiento debe tener ese proyecto
        2. Si metes a una ubicación con proyecto, el movimiento debe tener ese proyecto

        NOTA: Solo validar cuando se VALIDA el movimiento (state='done'), no durante creación/preparación
        """
        for move in self:
            # Solo validar cuando el movimiento está siendo validado (done)
            # No validar en: draft, waiting, confirmed, assigned
            if move.state != 'done':
                continue

            # Verificar ubicación ORIGEN
            if move.location_id.project_id:
                if not move.project_id:
                    raise ValidationError(
                        f"❌ No puedes sacar material de '{move.location_id.complete_name}'\n\n"
                        f"Esta ubicación pertenece al proyecto '{move.location_id.project_id.name}'.\n"
                        f"Debes asignar este proyecto al movimiento."
                    )
                if move.project_id != move.location_id.project_id:
                    raise ValidationError(
                        f"❌ Material protegido de otro proyecto!\n\n"
                        f"Ubicación origen: {move.location_id.complete_name}\n"
                        f"Pertenece a: {move.location_id.project_id.name}\n"
                        f"Intentas usarlo para: {move.project_id.name}\n\n"
                        f"No puedes usar materiales de otro proyecto."
                    )

            # Verificar ubicación DESTINO
            if move.location_dest_id.project_id:
                if not move.project_id:
                    raise ValidationError(
                        f"❌ No puedes meter material a '{move.location_dest_id.complete_name}'\n\n"
                        f"Esta ubicación pertenece al proyecto '{move.location_dest_id.project_id.name}'.\n"
                        f"Debes asignar este proyecto al movimiento."
                    )
                if move.project_id != move.location_dest_id.project_id:
                    raise ValidationError(
                        f"❌ Intentas meter material a una ubicación de otro proyecto!\n\n"
                        f"Ubicación destino: {move.location_dest_id.complete_name}\n"
                        f"Pertenece a: {move.location_dest_id.project_id.name}\n"
                        f"Material es para: {move.project_id.name}\n\n"
                        f"No puedes meter materiales de un proyecto en la ubicación de otro."
                    )
