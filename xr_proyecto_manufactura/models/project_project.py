# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ProjectProject(models.Model):
    _inherit = 'project.project'

    # Código único del proyecto
    project_code = fields.Char(
        string='Código Proyecto',
        required=True,
        copy=False,
        readonly=True,
        index=True,
        help='Código secuencial del proyecto (ej: PROY-0001)'
    )

    # Vinculaciones
    # NOTA: sale_order_id y analytic_account_id ya existen nativamente en project.project
    # sale_order_id es un campo related de sale_line_id (definido en módulo sale_project)
    # Usamos estos campos nativos sin redefinirlos

    warehouse_id = fields.Many2one(
        'stock.warehouse',
        string='Almacén',
        copy=False,
        help='Almacén donde se creó la ubicación del proyecto'
    )

    location_id = fields.Many2one(
        'stock.location',
        string='Ubicación de Almacén',
        copy=False,
        help='Ubicación interna donde se almacenan los materiales del proyecto'
    )

    # Información financiera
    budget_amount = fields.Monetary(
        string='Presupuesto',
        readonly=True,
        help='Monto total cotizado en la orden de venta'
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Moneda',
        readonly=True,
        default=lambda self: self.env.company.currency_id
    )

    currency_rate = fields.Float(
        string='Tasa de Cambio',
        digits=(12, 6),
        readonly=True,
        help='Tasa de cambio DOP/USD usada en la cotización'
    )

    # Campos computados para smart buttons
    purchase_count = fields.Integer(
        string='# Compras',
        compute='_compute_purchase_count'
    )

    picking_count = fields.Integer(
        string='# Movimientos',
        compute='_compute_picking_count'
    )

    invoice_count = fields.Integer(
        string='# Facturas',
        compute='_compute_invoice_count'
    )

    payment_count = fields.Integer(
        string='# Pagos',
        compute='_compute_payment_count'
    )

    production_count = fields.Integer(
        string='# Manufactura',
        compute='_compute_production_count'
    )

    stock_quant_count = fields.Integer(
        string='# Inventario',
        compute='_compute_stock_quant_count'
    )

    # Campos relacionales para notebooks
    picking_ids = fields.One2many(
        'stock.picking',
        'project_id',
        string='Movimientos de Inventario'
    )

    # Campos separados por tipo de operación (para filtrar en notebooks)
    picking_incoming_ids = fields.One2many(
        'stock.picking',
        'project_id',
        string='Entradas',
        domain=[('picking_type_code', '=', 'incoming')]
    )

    picking_outgoing_ids = fields.One2many(
        'stock.picking',
        'project_id',
        string='Salidas',
        domain=[('picking_type_code', '=', 'outgoing')]
    )

    picking_internal_ids = fields.One2many(
        'stock.picking',
        'project_id',
        string='Transferencias',
        domain=[('picking_type_code', '=', 'internal')]
    )

    purchase_ids = fields.One2many(
        'purchase.order',
        'project_id',
        string='Órdenes de Compra'
    )

    invoice_ids = fields.One2many(
        'account.move',
        'project_id',
        string='Facturas',
        domain=[('move_type', 'in', ['out_invoice', 'out_refund', 'in_invoice', 'in_refund'])]
    )

    # Campos separados para facturas de cliente y proveedor
    invoice_customer_ids = fields.One2many(
        'account.move',
        'project_id',
        string='Facturas Cliente',
        domain=[('move_type', 'in', ['out_invoice', 'out_refund'])]
    )

    invoice_supplier_ids = fields.One2many(
        'account.move',
        'project_id',
        string='Facturas Proveedor',
        domain=[('move_type', 'in', ['in_invoice', 'in_refund'])]
    )

    payment_ids = fields.One2many(
        'account.payment',
        'project_id',
        string='Pagos'
    )

    production_ids = fields.One2many(
        'mrp.production',
        'project_id',
        string='Órdenes de Manufactura'
    )

    # Campo para notas
    notes = fields.Html(
        string='Notas del Proyecto',
        help='Notas generales y observaciones del proyecto'
    )

    # Dashboard ejecutivo
    executive_summary_html = fields.Html(
        string='Resumen Ejecutivo',
        compute='_compute_executive_summary_html',
        sanitize=False,
        help='Dashboard visual con métricas clave del proyecto'
    )

    # ========== COMPUTED METHODS ==========

    def _compute_purchase_count(self):
        for project in self:
            project.purchase_count = self.env['purchase.order'].search_count([
                ('project_id', '=', project.id)
            ])

    def _compute_picking_count(self):
        for project in self:
            project.picking_count = self.env['stock.picking'].search_count([
                ('project_id', '=', project.id)
            ])

    def _compute_invoice_count(self):
        for project in self:
            project.invoice_count = self.env['account.move'].search_count([
                ('project_id', '=', project.id),
                ('move_type', 'in', ['out_invoice', 'out_refund', 'in_invoice', 'in_refund'])
            ])

    def _compute_payment_count(self):
        for project in self:
            project.payment_count = self.env['account.payment'].search_count([
                ('project_id', '=', project.id)
            ])

    def _compute_production_count(self):
        for project in self:
            project.production_count = self.env['mrp.production'].search_count([
                ('project_id', '=', project.id)
            ])

    def _compute_stock_quant_count(self):
        for project in self:
            if project.location_id:
                project.stock_quant_count = self.env['stock.quant'].search_count([
                    ('location_id', '=', project.location_id.id),
                    ('quantity', '>', 0)
                ])
            else:
                project.stock_quant_count = 0

    @api.depends('sale_order_id', 'purchase_ids', 'production_ids', 'invoice_customer_ids',
                 'invoice_supplier_ids', 'payment_ids', 'picking_outgoing_ids')
    def _compute_executive_summary_html(self):
        """Generar dashboard ejecutivo HTML con métricas clave"""
        for project in self:
            # TODO en DÓLARES (USD)
            usd = project.env.ref('base.USD')

            # Presupuesto = Monto total de la orden de venta
            total_proyecto = project.sale_order_id.amount_total if project.sale_order_id else 0.0

            # Pagos recibidos (cobros de cliente)
            pagos_recibidos = sum(project.payment_ids.filtered(
                lambda p: p.payment_type == 'inbound' and p.state in ('posted', 'reconciled')
            ).mapped('amount'))

            pendiente = total_proyecto - pagos_recibidos
            pct_cobrado = (pagos_recibidos / total_proyecto * 100) if total_proyecto else 0
            pct_pendiente = (pendiente / total_proyecto * 100) if total_proyecto else 0

            # Operaciones - SOLO CONTADORES
            compras_count = len(project.purchase_ids)
            manufactura_count = len(project.production_ids)
            facturas_cliente_count = len(project.invoice_customer_ids)
            facturas_proveedor_count = len(project.invoice_supplier_ids)

            # Inventario
            entregas_count = len(project.picking_outgoing_ids.filtered(lambda p: p.state == 'done'))
            salidas_count = len(project.picking_outgoing_ids)  # Todas las salidas
            movimientos_count = len(project.picking_ids)  # Todos los movimientos

            # Configuración del proyecto
            almacen_nombre = project.warehouse_id.name if project.warehouse_id else 'No configurado'
            ubicacion_nombre = project.location_id.name if project.location_id else 'No configurada'
            cuenta_analitica = project.analytic_account_id.display_name if project.analytic_account_id else 'No configurada'
            fecha_inicio = project.create_date.strftime('%d/%m/%Y') if project.create_date else '-'

            # Generar HTML estilo Bootstrap limpio (fondo blanco profesional)
            html = f"""
            <div style="font-family: Arial, sans-serif; background-color: #f8f9fa; border-radius: 8px;
                        padding: 15px; border: 1px solid #dee2e6; margin: 10px 0;">

                <h2 style="color: #333; margin-top: 0; margin-bottom: 15px; font-size: 18px; text-align: center;
                           border-bottom: 1px solid #dee2e6; padding-bottom: 10px;">
                    RESUMEN DEL PROYECTO
                </h2>

                <div style="background-color: #ffffff; padding: 10px; border-radius: 5px; margin-bottom: 15px;
                           text-align: center; border: 1px solid #e0e0e0;">
                    <div style="font-size: 18px; font-weight: bold; color: #28a745;">
                        MONTO TOTAL: ${total_proyecto:,.2f}
                    </div>
                </div>

                <div style="background-color: #ffffff; padding: 15px; border-radius: 5px; margin-bottom: 15px;
                           border: 1px solid #e0e0e0;">
                    <h3 style="color: #333; margin-top: 0; margin-bottom: 15px; font-size: 16px;
                               border-bottom: 1px solid #eee; padding-bottom: 5px;">BALANCE:</h3>

                    <table style="width: 100%; border-collapse: collapse; font-family: monospace; font-size: 15px;">
                        <tr>
                            <td style="width: 20px;"></td>
                            <td>Total Proyecto</td>
                            <td style="text-align: right; font-weight: bold;">${total_proyecto:,.2f}</td>
                        </tr>
                        <tr>
                            <td>-</td>
                            <td>Pagos Recibidos</td>
                            <td style="text-align: right;">${pagos_recibidos:,.2f}</td>
                        </tr>
                        <tr>
                            <td colspan="3" style="border-top: 1px solid #333; padding-top: 5px;"></td>
                        </tr>
                        <tr style="font-weight: bold;">
                            <td>=</td>
                            <td>Pendiente</td>
                            <td style="text-align: right;">${pendiente:,.2f}</td>
                        </tr>
                    </table>
                </div>

                <div style="background-color: #ffffff; padding: 15px; border-radius: 5px; border: 1px solid #e0e0e0;">
                    <h3 style="color: #333; margin-top: 0; margin-bottom: 15px; font-size: 16px;
                               border-bottom: 1px solid #eee; padding-bottom: 5px;">OPERACIONES:</h3>

                    <table style="width: 100%; font-size: 14px; color: #333;">
                        <tr>
                            <td style="width: 50%; vertical-align: top; padding-right: 15px;">
                                <!-- COLUMNA 1: ACTIVIDAD -->
                                <div style="line-height: 1.8;">
                                    <div style="padding: 5px 0;">📦 Órdenes de Compra: <strong>{compras_count}</strong></div>
                                    <div style="padding: 5px 0;">🏭 Manufactura: <strong>{manufactura_count}</strong></div>
                                    <div style="padding: 5px 0;">🧾 Facturas Cliente: <strong>{facturas_cliente_count}</strong></div>
                                    <div style="padding: 5px 0;">📄 Facturas Proveedor: <strong>{facturas_proveedor_count}</strong></div>
                                    <div style="padding: 5px 0; margin-top: 5px; border-top: 1px solid #eee; padding-top: 10px;">
                                        <strong>📦 Inventario:</strong>
                                    </div>
                                    <div style="padding: 3px 0 3px 20px;">• Entregas: <strong>{entregas_count}</strong></div>
                                    <div style="padding: 3px 0 3px 20px;">• Salidas: <strong>{salidas_count}</strong></div>
                                    <div style="padding: 3px 0 3px 20px;">• Movimientos: <strong>{movimientos_count}</strong></div>
                                </div>
                            </td>
                            <td style="width: 50%; vertical-align: top; padding-left: 15px; border-left: 1px solid #eee;">
                                <!-- COLUMNA 2: CONFIGURACIÓN -->
                                <div style="line-height: 1.8;">
                                    <div style="padding: 5px 0;">🏢 <strong>Almacén:</strong><br/><span style="color: #666; margin-left: 20px;">{almacen_nombre}</span></div>
                                    <div style="padding: 5px 0;">📍 <strong>Ubicación:</strong><br/><span style="color: #666; margin-left: 20px; font-size: 12px;">{ubicacion_nombre}</span></div>
                                    <div style="padding: 5px 0;">📊 <strong>Cuenta Analítica:</strong><br/><span style="color: #666; margin-left: 20px; font-size: 12px;">{cuenta_analitica}</span></div>
                                    <div style="padding: 5px 0;">📅 <strong>Fecha Inicio:</strong><br/><span style="color: #666; margin-left: 20px;">{fecha_inicio}</span></div>
                                </div>
                            </td>
                        </tr>
                    </table>
                </div>
            </div>
            """

            from markupsafe import Markup
            project.executive_summary_html = Markup(html)

    # ========== CREATE METHOD ==========

    @api.model_create_multi
    def create(self, vals_list):
        """Generar código secuencial para proyectos nuevos - SIEMPRE"""
        IrSequence = self.env['ir.sequence']
        for vals in vals_list:
            # SIEMPRE generar código nuevo, sin importar si viene o no
            # Usar sudo() para asegurar que tenemos permisos en la secuencia
            new_code = IrSequence.sudo().next_by_code('project.project.code')
            if not new_code:
                raise UserError(_('No se pudo generar código de proyecto. Verifica que la secuencia "project.project.code" exista.'))
            vals['project_code'] = new_code
        return super().create(vals_list)

    # ========== ACTION METHODS (Smart Buttons) ==========

    def action_view_purchase_orders(self):
        """Ver órdenes de compra del proyecto"""
        self.ensure_one()
        return {
            'name': f'Compras - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.order',
            'domain': [('project_id', '=', self.id)],
            'view_mode': 'tree,form',
            'context': {'default_project_id': self.id}
        }

    def action_view_stock_pickings(self):
        """Ver movimientos de inventario del proyecto"""
        self.ensure_one()
        return {
            'name': f'Movimientos - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'stock.picking',
            'domain': [('project_id', '=', self.id)],
            'view_mode': 'tree,form',
            'context': {'default_project_id': self.id}
        }

    def action_view_invoices(self):
        """Ver facturas del proyecto"""
        self.ensure_one()
        return {
            'name': f'Facturas - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'domain': [('project_id', '=', self.id), ('move_type', 'in', ['out_invoice', 'out_refund', 'in_invoice', 'in_refund'])],
            'view_mode': 'tree,form',
            'context': {'default_project_id': self.id}
        }

    def action_view_payments(self):
        """Ver pagos del proyecto"""
        self.ensure_one()
        return {
            'name': f'Pagos - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'account.payment',
            'domain': [('project_id', '=', self.id)],
            'view_mode': 'tree,form',
            'context': {'default_project_id': self.id}
        }

    def action_view_productions(self):
        """Ver órdenes de manufactura del proyecto"""
        self.ensure_one()
        return {
            'name': f'Manufactura - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'mrp.production',
            'domain': [('project_id', '=', self.id)],
            'view_mode': 'tree,form',
            'context': {'default_project_id': self.id}
        }

    def action_view_inventory(self):
        """Ver inventario actual del proyecto"""
        self.ensure_one()
        if not self.location_id:
            raise UserError(_('Este proyecto no tiene una ubicación de almacén asignada.'))

        return {
            'name': f'Inventario - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'stock.quant',
            'domain': [('location_id', '=', self.location_id.id)],
            'view_mode': 'tree',
            'context': {
                'search_default_internal_loc': 1,
                'search_default_productgroup': 1
            }
        }

    def action_view_sale_order(self):
        """Ver orden de venta origen"""
        self.ensure_one()
        if not self.sale_order_id:
            raise UserError(_('Este proyecto no tiene una orden de venta asociada.'))

        return {
            'name': 'Orden de Venta',
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': self.sale_order_id.id,
            'view_mode': 'form',
            'target': 'current'
        }

    def action_inventory_operations(self):
        """Abrir wizard de gestión de inventario"""
        self.ensure_one()

        return {
            'name': _('Gestión de Inventario - %s') % self.project_code,
            'type': 'ir.actions.act_window',
            'res_model': 'inventory.operation.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_project_id': self.id}
        }

    def action_create_manufacturing(self):
        """Abrir wizard de creación de manufactura"""
        self.ensure_one()

        if not self.location_id:
            raise UserError(_('Este proyecto no tiene una ubicación de almacén asignada.'))

        return {
            'name': _('Crear Manufactura - %s') % self.project_code,
            'type': 'ir.actions.act_window',
            'res_model': 'manufacturing.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_project_id': self.id}
        }

    def action_create_purchase_requisition(self):
        """Crear requisición de compra (OC vacía) para este proyecto"""
        self.ensure_one()

        if not self.sale_order_id:
            raise UserError(_('Este proyecto no tiene una orden de venta asociada.'))

        # Obtener proveedor por defecto de la configuración de la compañía
        company = self.env.company
        default_supplier = company.default_supplier_project_id

        if not default_supplier:
            raise UserError(
                _('Falta Configuración: No se ha configurado un proveedor por defecto para requisiciones.\n\n'
                  'Ve a: Ajustes → Compañías → pestaña "Configuración Proyecto" → '
                  'Selecciona el proveedor por defecto.\n\n'
                  'El usuario podrá cambiarlo después en cada requisición.')
            )

        # Crear orden de compra vacía con proveedor por defecto
        purchase_order = self.env['purchase.order'].create({
            'partner_id': default_supplier.id,
            'project_id': self.id,
            'origin': f"{self.project_code} - {self.sale_order_id.name}",
            'date_order': fields.Datetime.now(),
        })

        # Abrir el formulario de la OC recién creada
        return {
            'name': _('Requisición de Compra - %s') % self.project_code,
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.order',
            'res_id': purchase_order.id,
            'view_mode': 'form',
            'target': 'current',
        }
