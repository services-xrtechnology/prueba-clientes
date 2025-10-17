# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
from markupsafe import Markup


class SaleOrderVersionWizard(models.TransientModel):
    _name = 'sale.order.version.wizard'
    _description = 'Asistente para Crear Nueva Versión de Cotización'

    order_id = fields.Many2one(
        'sale.order',
        string='Cotización Actual',
        required=True,
        readonly=True
    )

    current_version = fields.Integer(
        string='Versión Actual',
        related='order_id.version_number',
        readonly=True
    )

    new_version = fields.Integer(
        string='Nueva Versión',
        compute='_compute_new_version',
        readonly=True
    )

    change_reason = fields.Text(
        string='Motivo del Cambio',
        required=True,
        placeholder='Ej: Cliente solicitó cambio de material de blackout a sheer y agregar 50 cojines decorativos'
    )

    @api.depends('order_id', 'current_version')
    def _compute_new_version(self):
        for wizard in self:
            wizard.new_version = wizard.current_version + 1

    def action_create_version(self):
        """Crear nueva versión de la cotización"""
        self.ensure_one()

        old_order = self.order_id

        # 1. CANCELAR versión actual y marcar como NO última
        old_order.write({
            'is_latest_version': False,
            'state': 'cancel'
        })

        # 2. Duplicar la orden completa
        new_order = old_order.copy({
            'version_number': self.new_version,
            'parent_version_id': old_order.id,
            'is_latest_version': True,
        })

        # 3. COPIAR COMPONENTES MANUALMENTE (Odoo no los copia automáticamente)
        for old_line in old_order.order_line:
            # Buscar la línea correspondiente en la nueva orden
            new_line = new_order.order_line.filtered(lambda l: l.sequence == old_line.sequence)
            if new_line and old_line.component_ids:
                # Copiar cada componente
                for old_component in old_line.component_ids:
                    old_component.copy({'order_line_id': new_line[0].id})

        # 3. Actualizar nombre con versión
        new_name = f"{new_order.name}-V{self.new_version}"
        new_order.write({'name': new_name})

        # 4. Registrar historial de cambios
        date_now = fields.Datetime.now().strftime('%d/%m/%Y %H:%M')

        # Construir historial acumulado
        previous_history = old_order.version_notes or ""

        new_history = Markup(f"""
        {previous_history}
        <div style="border-left: 3px solid #3498db; padding-left: 15px; margin-bottom: 15px;">
            <strong style="color: #3498db;">Versión {self.new_version}</strong> - {date_now}
            <p style="margin: 5px 0; color: #555;">
                <strong>Motivo:</strong> {self.change_reason}
            </p>
            <p style="margin: 5px 0; color: #666; font-size: 12px;">
                Creada desde: {old_order.name} (V{old_order.version_number})
            </p>
        </div>
        """)

        new_order.write({'version_notes': new_history})

        # 5. Mensaje en chatter de la nueva orden
        new_order.message_post(
            body=Markup(f"""
            <div style="background: #fff3cd; border-left: 4px solid #f39c12; padding: 15px;
                        border-radius: 5px; margin: 10px 0;">
                <h4 style="margin: 0 0 10px 0; color: #f39c12;">
                    📝 Nueva Versión Creada
                </h4>
                <p style="margin: 0; color: #666;">
                    <strong>Versión:</strong> {self.new_version}<br/>
                    <strong>Desde:</strong> {old_order.name} (V{old_order.version_number})<br/>
                    <strong>Motivo:</strong> {self.change_reason}
                </p>
            </div>
            """)
        )

        # 6. Mensaje en chatter de la versión anterior
        old_order.message_post(
            body=Markup(f"""
            <div style="background: #f8d7da; border-left: 4px solid #dc3545; padding: 15px;
                        border-radius: 5px; margin: 10px 0;">
                <h4 style="margin: 0 0 10px 0; color: #dc3545;">
                    ⚠️ Versión Obsoleta
                </h4>
                <p style="margin: 0; color: #666;">
                    Se creó una nueva versión: <strong>{new_order.name}</strong><br/>
                    Esta cotización quedó como referencia histórica.
                </p>
                <a href="/web#id={new_order.id}&view_type=form&model=sale.order"
                   style="display: inline-block; margin-top: 10px; background: #007bff; color: white;
                          padding: 6px 15px; text-decoration: none; border-radius: 4px; font-size: 13px;">
                    Ver Nueva Versión →
                </a>
            </div>
            """)
        )

        # 7. Abrir la nueva versión
        return {
            'name': _('Nueva Versión: %s') % new_order.name,
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': new_order.id,
            'view_mode': 'form',
            'target': 'current',
        }
