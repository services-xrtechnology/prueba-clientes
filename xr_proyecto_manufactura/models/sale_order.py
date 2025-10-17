# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    # Fase 1 - Cotizador
    profit_margin = fields.Float(
        string='Margen de Utilidad (%)',
        default=0.0,
        digits=(5, 2),
        help='Margen de utilidad global que se aplicará a todas las líneas de venta. '
             'Puede ser sobreescrito a nivel de línea individual.'
    )

    # Fase 2 - Proyecto
    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        readonly=True,
        copy=False,
        index=True,
        help='Proyecto creado automáticamente al confirmar esta orden de venta'
    )

    # Versionado de Cotizaciones
    version_number = fields.Integer(
        string='Versión',
        default=1,
        copy=False,
        help='Número de versión de esta cotización'
    )

    parent_version_id = fields.Many2one(
        'sale.order',
        string='Versión Anterior',
        copy=False,
        index=True,
        help='Cotización de la que se generó esta versión'
    )

    child_version_ids = fields.One2many(
        'sale.order',
        'parent_version_id',
        string='Versiones Nuevas',
        help='Versiones creadas a partir de esta cotización'
    )

    version_count = fields.Integer(
        string='# Versiones',
        compute='_compute_version_count'
    )

    all_version_ids = fields.Many2many(
        'sale.order',
        string='Todas las Versiones',
        compute='_compute_all_versions',
        help='Todas las versiones relacionadas (anteriores y posteriores)'
    )

    @api.depends('parent_version_id', 'child_version_ids')
    def _compute_all_versions(self):
        """Obtener TODAS las versiones relacionadas (árbol completo)"""
        for order in self:
            # Encontrar la raíz
            root = order
            while root.parent_version_id:
                root = root.parent_version_id

            # Recolectar todas las versiones desde la raíz
            all_versions = self.env['sale.order']
            all_versions |= root
            to_check = [root]

            while to_check:
                current = to_check.pop(0)
                for child in current.child_version_ids:
                    all_versions |= child
                    to_check.append(child)

            # Excluir la orden actual
            order.all_version_ids = all_versions - order

    is_latest_version = fields.Boolean(
        string='Es Última Versión',
        default=True,
        copy=False,
        help='Indica si esta es la versión más reciente'
    )

    version_notes = fields.Html(
        string='Historial de Cambios',
        copy=False,
        help='Registro de motivos y cambios entre versiones'
    )

    # Campo HTML consolidado de todas las líneas con componentes
    components_detail_html = fields.Html(
        string='Detalle Completo de Componentes',
        compute='_compute_components_detail_html',
        store=True,
        sanitize=False,
        help='Detalle consolidado de componentes y materiales de todas las líneas'
    )

    has_lines_with_components = fields.Boolean(
        string='Tiene Líneas con Componentes',
        compute='_compute_has_lines_with_components',
        store=True,
        help='Indica si al menos una línea tiene componentes definidos'
    )

    @api.depends('order_line.has_components')
    def _compute_has_lines_with_components(self):
        """Verificar si hay líneas con componentes"""
        for order in self:
            order.has_lines_with_components = any(line.has_components for line in order.order_line)

    @api.depends('order_line.component_detail_html', 'order_line.has_components')
    def _compute_components_detail_html(self):
        """Generar HTML consolidado de todas las líneas con componentes"""
        for order in self:
            if not order.has_lines_with_components:
                order.components_detail_html = '<p class="text-muted">No hay líneas con componentes definidos</p>'
                continue

            html = '''
            <div class="order-components-detail" style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; padding: 25px; background: #f7f9fb;">
                <div class="header" style="background: linear-gradient(135deg, #34495e 0%, #2c3e50 100%); color: white; padding: 30px; border-radius: 8px; margin-bottom: 35px; text-align: center; box-shadow: 0 4px 16px rgba(0,0,0,0.12);">
                    <h2 style="margin: 0; font-size: 28px; font-weight: 700; letter-spacing: -0.5px; color: white;">📋 Detalle de Componentes y Materiales</h2>
                    <p style="margin: 14px 0 0 0; opacity: 0.85; font-size: 14px; letter-spacing: 0.3px; color: white;">Desglose completo con explosión automática de BoMs</p>
                </div>
            '''

            # Iterar sobre líneas con componentes
            line_number = 1
            for line in order.order_line:
                if not line.has_components:
                    continue

                html += f'''
                <div class="line-detail" style="margin-bottom: 40px; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.08); border: 1px solid #e1e8ed;">
                    <div class="line-header" style="background: linear-gradient(135deg, #5dade2 0%, #3498db 100%); color: white; padding: 20px 25px;">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <span style="background: rgba(255,255,255,0.2); padding: 6px 16px; border-radius: 25px; font-size: 12px; margin-right: 15px; font-weight: 600; letter-spacing: 0.5px;">LÍNEA {line_number}</span>
                                <strong style="font-size: 20px; font-weight: 600;">{line.product_id.name}</strong>
                            </div>
                            <div style="text-align: right; background: rgba(255,255,255,0.15); padding: 10px 20px; border-radius: 6px;">
                                <div style="font-size: 11px; opacity: 0.85; margin-bottom: 4px; text-transform: uppercase; letter-spacing: 0.5px;">Cantidad</div>
                                <strong style="font-size: 22px; font-weight: 700;">{line.product_uom_qty:.2f}</strong>
                                <span style="font-size: 14px; opacity: 0.9; margin-left: 5px;">{line.product_uom.name}</span>
                            </div>
                        </div>
                    </div>
                    <div class="line-body" style="padding: 30px; background: #ffffff;">
                        {line.component_detail_html or '<p class="text-muted">Sin detalle disponible</p>'}
                    </div>
                    <div class="line-footer" style="background: #f7f9fb; padding: 20px 25px; border-top: 1px solid #e1e8ed; display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 20px;">
                        <div style="text-align: center; padding: 12px; background: white; border-radius: 6px; border: 1px solid #e1e8ed;">
                            <div style="color: #95a5a6; font-size: 11px; margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px;">Costo Unitario</div>
                            <strong style="color: #2c3e50; font-size: 20px; font-weight: 700;">${line.total_cost_usd:,.2f}</strong>
                        </div>
                        <div style="text-align: center; padding: 12px; background: white; border-radius: 6px; border: 1px solid #e1e8ed;">
                            <div style="color: #95a5a6; font-size: 11px; margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px;">Precio Unitario</div>
                            <strong style="color: #3498db; font-size: 22px; font-weight: 700;">${line.price_unit:,.2f}</strong>
                        </div>
                        <div style="text-align: center; padding: 12px; background: #3498db; border-radius: 6px; color: white;">
                            <div style="font-size: 11px; margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px; opacity: 0.9;">Total Línea</div>
                            <strong style="font-size: 24px; font-weight: 700;">${line.price_subtotal:,.2f}</strong>
                        </div>
                    </div>
                </div>
                '''
                line_number += 1

            html += '</div>'
            order.components_detail_html = html

    # ========== ACTION METHODS ==========

    def action_export_components_excel(self):
        """Abrir wizard para exportar componentes a Excel"""
        self.ensure_one()

        if not self.has_lines_with_components:
            raise UserError(_('Esta orden no tiene líneas con componentes definidos.'))

        return {
            'name': _('Exportar Componentes a Excel'),
            'type': 'ir.actions.act_window',
            'res_model': 'export.components.excel.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_order_id': self.id}
        }

    def action_view_project(self):
        """Smart button para ver el proyecto creado desde la orden de venta"""
        self.ensure_one()

        if not self.project_id:
            raise UserError(_('Esta orden de venta aún no tiene un proyecto asociado.\n\n'
                            'El proyecto se crea automáticamente al confirmar la orden.'))

        return {
            'name': _('Proyecto: %s') % self.project_id.project_code,
            'type': 'ir.actions.act_window',
            'res_model': 'project.project',
            'res_id': self.project_id.id,
            'view_mode': 'form',
            'target': 'current'
        }

    @api.depends('child_version_ids', 'parent_version_id')
    def _compute_version_count(self):
        """Calcular número TOTAL de versiones relacionadas (anteriores + posteriores)"""
        for order in self:
            # Contar versiones posteriores (hijas)
            count = len(order.child_version_ids)

            # Si tiene versión anterior, buscar cuántas versiones hay en total
            if order.parent_version_id:
                # Encontrar la raíz
                root = order
                while root.parent_version_id:
                    root = root.parent_version_id
                    count += 1  # Contar cada ancestro

                # Contar todas las versiones desde la raíz
                all_versions = [root]
                to_check = [root]
                while to_check:
                    current = to_check.pop(0)
                    for child in current.child_version_ids:
                        all_versions.append(child)
                        to_check.append(child)

                count = len(all_versions) - 1  # -1 porque no contamos la actual

            order.version_count = count

    @api.onchange('profit_margin')
    def _onchange_profit_margin(self):
        """Al cambiar margen global, propagar a líneas que no tengan margen personalizado"""
        if self.profit_margin and self.order_line:
            for line in self.order_line:
                # Solo actualizar si la línea no tiene margen personalizado
                # (esto se controla con un flag en la línea)
                if not line.has_custom_margin:
                    line.profit_margin = self.profit_margin

    def action_create_new_version(self):
        """Abrir wizard para crear nueva versión de la cotización"""
        self.ensure_one()

        if self.state not in ['draft', 'sent']:
            raise UserError(_('Solo puedes crear nuevas versiones de cotizaciones en borrador o enviadas.'))

        if self.project_id:
            raise UserError(_('Esta orden ya tiene un proyecto confirmado. No se pueden crear versiones de órdenes confirmadas.'))

        return {
            'name': _('Nueva Versión de Cotización'),
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.version.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_order_id': self.id}
        }

    def action_view_versions(self):
        """Ver todas las versiones relacionadas (anteriores y posteriores)"""
        self.ensure_one()

        # Encontrar la versión raíz (primera versión)
        root_version = self
        while root_version.parent_version_id:
            root_version = root_version.parent_version_id

        # Obtener todas las versiones (raíz + todas las hijas recursivamente)
        all_versions = root_version
        versions_to_check = [root_version]

        while versions_to_check:
            current = versions_to_check.pop(0)
            for child in current.child_version_ids:
                if child not in all_versions:
                    all_versions |= child
                    versions_to_check.append(child)

        return {
            'name': _('Versiones de %s') % root_version.name,
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'domain': [('id', 'in', all_versions.ids)],
            'view_mode': 'tree,form',
            'context': {'search_default_group_by_version': 1}
        }

    # ========== FASE 2: CREACIÓN AUTOMÁTICA DE PROYECTO ==========

    def action_confirm(self):
        """Override para crear proyecto automáticamente al confirmar orden de venta"""
        res = super(SaleOrder, self).action_confirm()

        for order in self:
            # Solo crear proyecto si no existe uno ya
            if not order.project_id:
                order._create_project_from_order()

        return res

    def _create_project_from_order(self):
        """Crear proyecto completo con cuenta analítica y ubicación de almacén"""
        self.ensure_one()

        # Obtener configuración de la compañía
        company = self.company_id
        warehouse = company.warehouse_project_id
        analytic_plan = company.analytic_plan_id

        if not warehouse:
            raise UserError(
                _('Falta Configuración: No se ha configurado un almacén para proyectos.\n\n'
                  'Ve a: Ajustes → Compañías → pestaña "Configuración Proyecto" → '
                  'Selecciona el almacén donde se crearán las ubicaciones.')
            )

        if not analytic_plan:
            raise UserError(
                _('Falta Configuración: No se ha configurado un plan analítico para proyectos.\n\n'
                  'Ve a: Ajustes → Compañías → pestaña "Configuración Proyecto" → '
                  'Selecciona el plan analítico para tracking financiero.')
            )

        # 1. Obtener primera línea de venta para vincular
        first_line = self.order_line[0] if self.order_line else False
        if not first_line:
            raise UserError(_('La orden de venta debe tener al menos una línea para crear el proyecto.'))

        # 2. Crear el Proyecto
        # Nombre temporal, se actualizará después de tener el código
        project = self.env['project.project'].create({
            'name': 'Temporal',  # Se actualizará después
            'partner_id': self.partner_id.id,
            'user_id': self.user_id.id,
            'sale_line_id': first_line.id,  # Campo nativo que hace que sale_order_id funcione
            'warehouse_id': warehouse.id,
            'budget_amount': self.amount_total,
            'currency_id': self.currency_id.id,
            'currency_rate': self.currency_rate if hasattr(self, 'currency_rate') else 1.0,
        })

        # 3. Actualizar nombre del proyecto con la nomenclatura correcta
        # Formato: PROY-XXXX - SO00XX - Cliente
        project_name = f"{project.project_code} - {self.name} - {self.partner_id.name}"
        project.write({'name': project_name})

        # 4. Vincular la línea al proyecto (bidireccional)
        first_line.write({'project_id': project.id})

        # 5. Crear Cuenta Analítica
        analytic_account = self.env['account.analytic.account'].create({
            'name': f"{project.project_code} - {self.partner_id.name}",
            'code': project.project_code,
            'plan_id': analytic_plan.id,
            'partner_id': self.partner_id.id,
        })

        # Vincular cuenta analítica al proyecto
        project.write({'analytic_account_id': analytic_account.id})

        # 6. Crear Ubicación de Almacén
        # Nomenclatura: PROY-XXXX - SO00XX - Cliente
        location_name = f"{project.project_code} - {self.name} - {self.partner_id.name}"
        location = self.env['stock.location'].create({
            'name': location_name,
            'location_id': warehouse.lot_stock_id.id,  # WH/Stock como padre
            'usage': 'internal',
            'project_id': project.id,
        })

        # Vincular ubicación al proyecto
        project.write({'location_id': location.id})

        # 4. Vincular proyecto a la orden de venta
        self.write({'project_id': project.id})

        # 5. Mensaje elegante en chatter con Markup
        from markupsafe import Markup

        # Preparar información de moneda y tasa
        order_currency = self.currency_id
        company_currency = company.currency_id
        show_exchange_rate = (order_currency != company_currency)
        exchange_rate_info = ""

        if show_exchange_rate:
            # Obtener la tasa correcta (inversa de currency_rate)
            # Si currency_rate = 0.0167 (1 DOP = 0.0167 USD)
            # Entonces tasa real = 1 / 0.0167 = 60 (1 USD = 60 DOP)
            rate = self.currency_rate if hasattr(self, 'currency_rate') and self.currency_rate else 1.0

            if rate and rate != 1.0:
                # Invertir la tasa para mostrar correctamente
                # Si order_currency es USD y company es DOP
                # Queremos mostrar: 1 USD = X DOP
                if order_currency == company_currency:
                    tasa_display = 1.0
                else:
                    # Usar la tasa inversa para mostrar correctamente
                    tasa_display = 1.0 / rate if rate > 0 else 1.0

                exchange_rate_info = f"""
                    <div style="margin-bottom: 12px;">
                        <span style="color: #6c757d; font-size: 13px; display: inline-block; width: 140px;">
                            💱 Tasa de Cambio:
                        </span>
                        <span style="color: #333; font-weight: 600; font-size: 13px;">
                            1 {order_currency.name} = {tasa_display:.2f} {company_currency.name}
                        </span>
                    </div>
                """
            else:
                exchange_rate_info = ""

        message_html = Markup(f"""
        <div style="background: white; border: 2px solid #e0e0e0; border-radius: 10px; padding: 25px;
                    margin: 15px 0; box-shadow: 0 4px 12px rgba(0,0,0,0.08);">

            <h3 style="margin: 0 0 10px 0; color: #27ae60; font-size: 20px; font-weight: 600;">
                Proyecto Creado Exitosamente
            </h3>
            <p style="margin: 0 0 20px 0; color: #666; font-size: 14px;">
                Sistema configurado automáticamente y listo para operar
            </p>

            <div style="background: #f8f9fa; padding: 18px; border-radius: 8px; margin-bottom: 18px;
                        border: 1px solid #e9ecef;">
                <div style="margin-bottom: 12px;">
                    <span style="color: #6c757d; font-size: 13px; display: inline-block; width: 140px;">
                        📌 Código:
                    </span>
                    <span style="color: #333; font-weight: 600; font-size: 14px;">
                        {project.project_code}
                    </span>
                </div>
                <div style="margin-bottom: 12px;">
                    <span style="color: #6c757d; font-size: 13px; display: inline-block; width: 140px;">
                        💰 Monto Total:
                    </span>
                    <span style="color: #333; font-weight: 600; font-size: 14px;">
                        {order_currency.symbol}{self.amount_total:,.2f}
                    </span>
                </div>
                {exchange_rate_info}
                <div style="margin-bottom: 12px;">
                    <span style="color: #6c757d; font-size: 13px; display: inline-block; width: 140px;">
                        📊 Cuenta Analítica:
                    </span>
                    <span style="color: #333; font-size: 13px;">
                        {analytic_account.display_name}
                    </span>
                </div>
                <div>
                    <span style="color: #6c757d; font-size: 13px; display: inline-block; width: 140px;">
                        📦 Ubicación:
                    </span>
                    <span style="color: #333; font-size: 12px;">
                        {location.complete_name}
                    </span>
                </div>
            </div>

            <div style="text-align: center; margin-bottom: 15px;">
                <a href="/web#id={project.id}&view_type=form&model=project.project"
                   style="display: inline-block; background: #007bff; color: white;
                          padding: 10px 24px; text-decoration: none; border-radius: 6px;
                          font-weight: 500; font-size: 14px; box-shadow: 0 2px 4px rgba(0,123,255,0.2);">
                    🎯 Ver Proyecto
                </a>
            </div>

            <div style="padding-top: 12px; border-top: 1px solid #e9ecef;
                        font-size: 12px; color: #6c757d; text-align: center;">
                💡 Accede al dashboard ejecutivo y gestión completa del proyecto
            </div>

        </div>
        """)

        self.message_post(body=message_html)

        return project

    def _create_invoices(self, grouped=False, final=False, date=None):
        """Override para asignar proyecto a las facturas creadas desde orden de venta"""
        invoices = super()._create_invoices(grouped=grouped, final=final, date=date)

        # Asignar proyecto a cada factura creada
        for invoice in invoices:
            # Buscar la orden de venta origen
            sale_order = invoice.line_ids.mapped('sale_line_ids').mapped('order_id')
            if sale_order and sale_order.project_id:
                invoice.write({'project_id': sale_order[0].project_id.id})

        return invoices

    def _action_confirm(self):
        """Override para asignar proyecto a pickings de entrega creados automáticamente"""
        res = super()._action_confirm()

        # Asignar proyecto a todos los pickings creados desde esta orden
        for order in self:
            if order.project_id:
                for picking in order.picking_ids:
                    if not picking.project_id:
                        picking.write({'project_id': order.project_id.id})
                        # Actualizar movimientos
                        for move in picking.move_ids:
                            if not move.project_id:
                                move.write({'project_id': order.project_id.id})

        return res