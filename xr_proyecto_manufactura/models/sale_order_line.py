# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    # Vinculación con proyecto
    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        copy=False,
        index=True,
        help='Proyecto asociado a esta línea de venta'
    )

    @api.onchange('project_id')
    def _onchange_project_analytic(self):
        """Asignar cuenta analítica automáticamente desde el proyecto"""
        if self.project_id and self.project_id.analytic_account_id:
            self.analytic_distribution = {
                str(self.project_id.analytic_account_id.id): 100
            }

    def copy_data(self, default=None):
        """Override copy_data para asegurar que componentes se copien"""
        data = super().copy_data(default=default)

        # Asegurar que componentes se copien en los datos
        # Este método se llama ANTES de copy() y prepara los valores
        return data

    def copy(self, default=None):
        """Override para copiar componentes manualmente con sus sub-componentes"""
        if default is None:
            default = {}

        # Copiar la línea primero
        new_line = super().copy(default=default)

        # Forzar copia de componentes manualmente
        # Mapeo de componentes viejos a nuevos para mantener jerarquía
        component_map = {}

        for old_component in self.component_ids:
            # Copiar cada componente
            new_component = old_component.copy({
                'order_line_id': new_line.id,
            })
            component_map[old_component.id] = new_component.id

        # Recalcular costos de la nueva línea
        new_line._compute_cost_from_components()
        new_line._compute_component_detail_html()

        return new_line

    # Relación con componentes
    component_ids = fields.One2many(
        'sale.order.line.component',
        'order_line_id',
        string='Componentes',
        help='Componentes que conforman este producto'
    )

    # Margen de utilidad
    profit_margin = fields.Float(
        string='Margen de Utilidad (%)',
        digits=(5, 2),
        help='Margen de utilidad para esta línea. Si no se especifica, usa el margen global de la orden.'
    )
    has_custom_margin = fields.Boolean(
        string='Margen Personalizado',
        default=False,
        help='Indica si esta línea tiene un margen diferente al global'
    )

    # Costos calculados desde componentes
    total_cost_usd = fields.Float(
        string='Costo Total (USD)',
        compute='_compute_cost_from_components',
        store=True,
        digits='Product Price',
        help='Suma de costos de todos los componentes nivel raíz'
    )
    component_count = fields.Integer(
        string='# Componentes',
        compute='_compute_component_count',
        help='Cantidad de componentes nivel raíz'
    )
    has_components = fields.Boolean(
        string='Tiene Componentes',
        compute='_compute_has_components',
        store=True
    )

    # Campo HTML con detalle visual
    component_detail_html = fields.Html(
        string='Detalle de Componentes',
        compute='_compute_component_detail_html',
        store=True,
        sanitize=False,
        help='Visualización jerárquica de componentes con costos'
    )

    # Fotos del producto/línea para cotización
    image_1 = fields.Binary(
        string='Foto 1',
        attachment=True,
        help='Primera imagen del producto que aparecerá en la cotización'
    )
    image_1_filename = fields.Char(
        string='Nombre Foto 1'
    )
    image_2 = fields.Binary(
        string='Foto 2',
        attachment=True,
        help='Segunda imagen del producto que aparecerá en la cotización'
    )
    image_2_filename = fields.Char(
        string='Nombre Foto 2'
    )

    # price_unit es campo nativo de Odoo, no lo redefinimos
    # El wizard lo actualiza directamente con write()

    # ========== COMPUTED FIELDS ==========

    @api.depends('component_ids')
    def _compute_component_count(self):
        for line in self:
            # Contar todos los componentes (ya no hay jerarquía)
            line.component_count = len(line.component_ids)

    @api.depends('component_ids')
    def _compute_has_components(self):
        for line in self:
            line.has_components = bool(line.component_ids)

    @api.depends('component_ids.total_cost_usd')
    def _compute_cost_from_components(self):
        """Calcula el costo total desde todos los componentes"""
        for line in self:
            if line.component_ids:
                # Sumar todos los componentes (ya están explotados recursivamente)
                line.total_cost_usd = sum(comp.total_cost_usd for comp in line.component_ids)
            else:
                line.total_cost_usd = 0.0

    # price_unit se mantiene como campo estándar de Odoo
    # El wizard lo actualiza manualmente al aplicar precio

    @api.depends(
        'component_ids',
        'component_ids.product_id',
        'component_ids.quantity',
        'component_ids.total_cost_usd',
        'component_ids.materials_detail',
        'total_cost_usd',
        'profit_margin',
        'price_unit'
    )
    def _compute_component_detail_html(self):
        """Genera HTML visual de componentes con explosión automática de BoMs"""
        for line in self:
            if not line.has_components:
                line.component_detail_html = '<p class="text-muted">Sin componentes definidos</p>'
                continue

            line.component_detail_html = line._generate_component_html()

    def _generate_component_html(self):
        """Genera el HTML formateado mostrando componentes y su explosión de BoM automática"""
        self.ensure_one()
        import json

        if not self.component_ids:
            return '<p class="text-muted">Sin componentes</p>'

        # Determinar margen aplicado
        margin = self.profit_margin if self.has_custom_margin else self.order_id.profit_margin

        html = f'''
        <div class="component-detail-container" style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #ffffff;">

            <!-- Resumen Simple -->
            <div style="display: flex; justify-content: space-between; align-items: center; padding: 20px; background: #f8fafb; border-bottom: 1px solid #e8ecef; margin-bottom: 25px;">
                <div>
                    <div style="color: #64748b; font-size: 12px; margin-bottom: 4px;">Costo Total</div>
                    <div style="color: #1e293b; font-size: 22px; font-weight: 600;">${self.total_cost_usd:,.2f}</div>
                </div>
                <div style="text-align: center;">
                    <div style="color: #64748b; font-size: 12px; margin-bottom: 4px;">Margen</div>
                    <div style="color: #1e293b; font-size: 22px; font-weight: 600;">{margin:.1f}%</div>
                </div>
                <div style="text-align: right;">
                    <div style="color: #64748b; font-size: 12px; margin-bottom: 4px;">Precio Venta</div>
                    <div style="color: #3b82f6; font-size: 24px; font-weight: 700;">${self.price_unit:,.2f}</div>
                </div>
            </div>

            <!-- Componentes -->
            <div style="padding: 0 20px 20px 20px;">
        '''

        # Mostrar cada componente con jerarquía clara
        for idx, component in enumerate(self.component_ids, 1):
            html += f'''
            <div class="component-main" style="margin-bottom: 25px;">
                <!-- Header del Componente -->
                <div style="display: flex; justify-content: space-between; align-items: center; padding: 12px 16px; background: #eff6ff; border-left: 4px solid #3b82f6; margin-bottom: 12px;">
                    <div>
                        <span style="color: #64748b; font-size: 11px; margin-right: 10px;">#{idx}</span>
                        <strong style="font-size: 15px; color: #1e293b; font-weight: 600;">{component.product_id.name}</strong>
                        <span style="color: #94a3b8; margin-left: 10px; font-size: 13px;">× {component.quantity:.2f}</span>
                    </div>
                    <strong style="font-size: 17px; color: #3b82f6; font-weight: 700;">${component.total_cost_usd:,.2f}</strong>
                </div>
            '''

            # Mostrar explosión de BoM si existe
            if component.materials_detail:
                try:
                    explosion_tree = json.loads(component.materials_detail)
                    html += '<div style="margin-left: 20px;">'
                    html += self._render_bom_explosion_tree(explosion_tree, component.currency_rate)
                    html += '</div>'
                except:
                    pass

            html += '</div>'

        # Footer minimalista
        if self.component_ids:
            sample_rate = self.component_ids[0].currency_rate
            html += f'''
            </div>
            <div style="margin-top: 15px; padding: 12px 20px; background: #f8fafb; border-top: 1px solid #e8ecef; text-align: center; font-size: 12px; color: #64748b;">
                <strong style="color: #1e293b;">Tasa:</strong> 1 USD = {sample_rate:.4f} DOP
            </div>
        </div>
        '''
        else:
            html += '</div></div>'

        return html

    def _render_bom_explosion_tree(self, tree, currency_rate, level=0, show_dop=False):
        """Renderiza árbol de explosión de BoM minimalista"""
        indent = level * 20

        html = ''

        # Mostrar materiales simples
        if tree.get('materials'):
            html += '<div style="margin-bottom: 15px;">'
            html += '<div style="color: #64748b; font-size: 12px; margin-bottom: 8px; font-weight: 500;">MATERIALES</div>'
            html += '<table style="width: 100%; font-size: 13px; border-collapse: collapse;">'

            for mat in tree['materials']:
                html += f'''
                <tr style="border-bottom: 1px solid #f1f5f9;">
                    <td style="padding: 8px 0; color: #334155;">{mat['name']}</td>
                    <td style="padding: 8px 0; text-align: center; color: #94a3b8; width: 80px;">× {mat['quantity']:.2f}</td>
                    <td style="padding: 8px 0; text-align: right; color: #3b82f6; font-weight: 600; width: 100px;">${mat['cost_usd']:.2f}</td>
                </tr>
                '''
            html += '</table></div>'

        # Renderizar hijos (sub-BoMs) recursivamente con indentación
        if tree.get('children'):
            for child in tree['children']:
                html += f'''
                <div style="margin-top: 10px; margin-left: 15px; padding: 10px; background: #fafbfc; border-left: 2px solid #cbd5e1; border-radius: 3px;">
                    <div style="color: #475569; margin-bottom: 8px; font-size: 13px; font-weight: 500;">
                        ↳ {child['product']} <span style="color: #94a3b8; font-size: 12px;">(× {child['quantity']:.2f})</span>
                    </div>
                '''
                html += self._render_bom_explosion_tree(child, currency_rate, level + 1, show_dop)
                html += '</div>'

        return html

    # ========== ONCHANGE METHODS ==========

    @api.onchange('profit_margin')
    def _onchange_profit_margin(self):
        """Al cambiar margen de la línea, marcar como personalizado"""
        if self.profit_margin != self.order_id.profit_margin:
            self.has_custom_margin = True
        else:
            self.has_custom_margin = False

    # ========== ACTION METHODS ==========

    def action_open_component_wizard(self):
        """Abrir wizard para gestionar componentes"""
        self.ensure_one()

        # Validar que la orden esté en borrador
        if self.order_id.state not in ['draft', 'sent']:
            raise UserError(_('Solo puede editar componentes cuando la orden está en borrador o enviada.'))

        # Crear contexto para el wizard
        ctx = {
            'default_order_line_id': self.id,
            'active_id': self.id,
            'active_model': 'sale.order.line',
        }

        return {
            'name': _('Gestionar Componentes: %s') % self.product_id.name,
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.component.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': ctx,
        }

    def action_view_components(self):
        """Ver componentes en vista de árbol"""
        self.ensure_one()

        return {
            'name': _('Componentes: %s') % self.product_id.name,
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.line.component',
            'domain': [('order_line_id', '=', self.id)],
            'view_mode': 'tree,form',
            'context': {'default_order_line_id': self.id},
        }