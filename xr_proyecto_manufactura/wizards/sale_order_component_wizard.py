# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleOrderComponentWizard(models.TransientModel):
    _name = 'sale.order.component.wizard'
    _description = 'Wizard Calculadora de Precio con Componentes'

    # Línea de venta asociada
    order_line_id = fields.Many2one(
        'sale.order.line',
        string='Línea de Venta',
        required=True,
        readonly=True
    )
    product_id = fields.Many2one(
        'product.product',
        string='Producto Final',
        related='order_line_id.product_id',
        readonly=True
    )

    # Tasa de cambio (solo lectura desde el sistema)
    company_currency_id = fields.Many2one(
        'res.currency',
        string='Moneda Compañía',
        related='order_line_id.company_id.currency_id',
        readonly=True
    )
    order_currency_id = fields.Many2one(
        'res.currency',
        string='Moneda Orden',
        related='order_line_id.currency_id',
        readonly=True
    )
    currency_rate = fields.Float(
        string='Tasa de Cambio (DOP/USD)',
        digits=(12, 4),
        readonly=True,
        help='Tasa de cambio actual del sistema Odoo'
    )
    rate_date = fields.Date(
        string='Fecha',
        readonly=True
    )

    # Margen de utilidad
    profit_margin = fields.Float(
        string='Margen de Utilidad (%)',
        digits=(5, 2),
        help='Porcentaje de margen que se aplicará sobre el costo total'
    )

    # Lista de componentes (simple, sin jerarquía)
    component_ids = fields.One2many(
        'sale.order.component.wizard.line',
        'wizard_id',
        string='Componentes'
    )

    # Totales calculados
    total_cost_usd = fields.Float(
        string='Costo Total (USD)',
        compute='_compute_totals',
        digits='Product Price'
    )
    total_price_usd = fields.Float(
        string='Precio Final (USD)',
        compute='_compute_totals',
        digits='Product Price',
        help='Costo + Margen'
    )
    margin_amount_usd = fields.Float(
        string='Margen en USD',
        compute='_compute_totals',
        digits='Product Price'
    )
    component_count = fields.Integer(
        string='# Componentes',
        compute='_compute_totals'
    )

    # ========== COMPUTED FIELDS ==========

    @api.depends('component_ids.total_cost_usd', 'profit_margin')
    def _compute_totals(self):
        """Calcular totales"""
        for wizard in self:
            wizard.component_count = len(wizard.component_ids)
            wizard.total_cost_usd = sum(comp.total_cost_usd for comp in wizard.component_ids)

            # Aplicar margen
            margin_multiplier = 1 + (wizard.profit_margin / 100.0)
            wizard.total_price_usd = wizard.total_cost_usd * margin_multiplier
            wizard.margin_amount_usd = wizard.total_price_usd - wizard.total_cost_usd

    # ========== DEFAULT METHODS ==========

    @api.model
    def default_get(self, fields_list):
        """Cargar componentes existentes, margen y calcular tasa actual"""
        res = super().default_get(fields_list)

        order_line_id = self._context.get('default_order_line_id') or self._context.get('active_id')
        if order_line_id:
            order_line = self.env['sale.order.line'].browse(order_line_id)
            res['order_line_id'] = order_line.id

            # Calcular tasa de cambio actual (SIEMPRE USD, no importa moneda de orden)
            company = order_line.company_id
            company_currency = company.currency_id
            today = fields.Date.today()

            # Buscar USD siempre
            usd_currency = self.env['res.currency'].search([('name', '=', 'USD')], limit=1)

            res['rate_date'] = today

            if usd_currency and company_currency and usd_currency != company_currency:
                # Buscar el rate de USD
                currency_rate_obj = self.env['res.currency.rate'].search([
                    ('currency_id', '=', usd_currency.id),
                    ('company_id', 'in', [company.id, False]),
                    ('name', '<=', today),
                ], order='name desc', limit=1)

                if currency_rate_obj and currency_rate_obj.rate > 0:
                    # rate es: 1 DOP = X USD, entonces inverse es: 1 USD = 1/rate DOP
                    res['currency_rate'] = 1.0 / currency_rate_obj.rate
                else:
                    res['currency_rate'] = 58.50
            else:
                res['currency_rate'] = 1.0 if usd_currency == company_currency else 58.50

            # Cargar margen (de línea o global)
            if order_line.has_custom_margin:
                res['profit_margin'] = order_line.profit_margin
            else:
                res['profit_margin'] = order_line.order_id.profit_margin

            # Cargar componentes existentes
            if order_line.component_ids:
                component_lines = []
                for component in order_line.component_ids:
                    component_lines.append((0, 0, {
                        'product_id': component.product_id.id,
                        'quantity': component.quantity,
                        'sequence': component.sequence,
                    }))
                res['component_ids'] = component_lines

        return res

    # ========== ACTION METHODS ==========

    def action_refresh_rate(self):
        """Actualizar tasa de cambio manualmente (para debug)"""
        self.ensure_one()

        company = self.order_line_id.company_id
        company_currency = company.currency_id
        today = fields.Date.today()

        # SIEMPRE buscar USD (forzado, no importa la moneda de la orden)
        usd_currency = self.env['res.currency'].search([('name', '=', 'USD')], limit=1)

        # Log para debug
        import logging
        _logger = logging.getLogger(__name__)
        _logger.info("=== DEBUG TASA DE CAMBIO ===")
        _logger.info(f"USD Currency: {usd_currency.name if usd_currency else 'NO ENCONTRADO'} (ID: {usd_currency.id if usd_currency else 'N/A'})")
        _logger.info(f"Company Currency: {company_currency.name} (ID: {company_currency.id})")
        _logger.info(f"Fecha: {today}")

        if usd_currency and company_currency and usd_currency != company_currency:
            # Buscar el rate de USD (siempre)
            currency_rate_obj = self.env['res.currency.rate'].search([
                ('currency_id', '=', usd_currency.id),
                ('company_id', 'in', [company.id, False]),
                ('name', '<=', today),
            ], order='name desc', limit=1)

            _logger.info(f"Currency Rate encontrado: {currency_rate_obj}")
            if currency_rate_obj:
                _logger.info(f"Rate: {currency_rate_obj.rate}")

            if currency_rate_obj and currency_rate_obj.rate > 0:
                # rate es: 1 DOP = X USD
                # Lo que necesitamos es: 1 USD = Y DOP
                # Por lo tanto: Y = 1 / X
                calculated_rate = 1.0 / currency_rate_obj.rate
                _logger.info(f"✅ Calculando 1/rate: 1/{currency_rate_obj.rate} = {calculated_rate}")
            else:
                calculated_rate = 58.50
                _logger.info("⚠️ No se encontró rate válido, usando default 58.50")
        elif usd_currency == company_currency:
            calculated_rate = 1.0
            _logger.info("⚠️ Compañía en USD, tasa = 1.0")
        else:
            calculated_rate = 58.50
            _logger.info("⚠️ USD no encontrado, usando default 58.50")

        self.write({
            'currency_rate': calculated_rate,
            'rate_date': today,
        })

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Tasa Actualizada'),
                'message': _('Tasa: 1 USD = %.4f DOP\nRevisa el log del servidor para más detalles.') % calculated_rate,
                'type': 'info',
                'sticky': False,
            }
        }

    def action_apply_price(self):
        """Aplicar precio calculado a la línea de venta"""
        self.ensure_one()

        if not self.component_ids:
            raise UserError(_('Debe agregar al menos un componente antes de aplicar el precio.'))

        # Guardar componentes
        self._save_components()

        # Aplicar precio a la línea
        self.order_line_id.write({
            'price_unit': self.total_price_usd,
        })

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('✅ Precio Aplicado'),
                'message': _('Precio actualizado: $%.2f USD por unidad') % self.total_price_usd,
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }

    def action_save(self):
        """Guardar componentes sin cerrar (para seguir editando)"""
        self.ensure_one()

        if not self.component_ids:
            raise UserError(_('Debe agregar al menos un componente.'))

        # Guardar componentes
        self._save_components()

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('✅ Guardado'),
                'message': _('Componentes guardados. Puede seguir editando o aplicar el precio.'),
                'type': 'success',
                'sticky': False,
            }
        }

    def _save_components(self):
        """Método auxiliar para guardar componentes"""
        self.ensure_one()

        # Eliminar componentes existentes
        self.order_line_id.component_ids.unlink()

        # Crear nuevos componentes
        for wizard_line in self.component_ids:
            self.env['sale.order.line.component'].create({
                'order_line_id': self.order_line_id.id,
                'product_id': wizard_line.product_id.id,
                'quantity': wizard_line.quantity,
                'sequence': wizard_line.sequence,
                'currency_rate': self.currency_rate,
            })

        # Actualizar margen en la línea
        if self.profit_margin != self.order_line_id.order_id.profit_margin:
            self.order_line_id.write({
                'profit_margin': self.profit_margin,
                'has_custom_margin': True,
            })
        else:
            self.order_line_id.write({
                'profit_margin': self.profit_margin,
                'has_custom_margin': False,
            })

    def action_cancel(self):
        """Cancelar sin guardar"""
        return {'type': 'ir.actions.act_window_close'}


class SaleOrderComponentWizardLine(models.TransientModel):
    _name = 'sale.order.component.wizard.line'
    _description = 'Línea de Componente en Wizard'
    _order = 'sequence, id'

    wizard_id = fields.Many2one(
        'sale.order.component.wizard',
        string='Wizard',
        required=True,
        ondelete='cascade'
    )

    # Datos del componente
    product_id = fields.Many2one(
        'product.product',
        string='Producto',
        required=True,
        domain="[('bom_ids', '!=', False), ('sale_ok', '=', False)]",
        help='Seleccione un componente con Lista de Materiales (productos finales excluidos)'
    )
    bom_id = fields.Many2one(
        'mrp.bom',
        string='BoM',
        compute='_compute_bom_id',
        store=True
    )
    quantity = fields.Float(
        string='Cantidad',
        default=1.0,
        required=True,
        digits='Product Unit of Measure'
    )
    sequence = fields.Integer(
        string='Secuencia',
        default=10
    )
    currency_rate = fields.Float(
        related='wizard_id.currency_rate',
        string='Tasa',
        readonly=True
    )

    # Costos calculados
    total_cost_dop = fields.Float(
        string='Costo (DOP)',
        compute='_compute_costs',
        digits='Product Price'
    )
    total_cost_usd = fields.Float(
        string='Costo (USD)',
        compute='_compute_costs',
        digits='Product Price'
    )

    @api.depends('product_id')
    def _compute_bom_id(self):
        """Auto-llenar BoM desde el producto"""
        for line in self:
            if line.product_id:
                bom = self.env['mrp.bom'].search([
                    ('product_id', '=', line.product_id.id),
                ], limit=1)
                line.bom_id = bom
            else:
                line.bom_id = False

    @api.depends('bom_id', 'product_id', 'quantity', 'currency_rate')
    def _compute_costs(self):
        """Calcular costos explotando BoM recursivamente (igual que modelo real)"""
        for line in self:
            if line.bom_id:
                # Usar método del modelo real para consistencia
                component_temp = self.env['sale.order.line.component'].new({
                    'product_id': line.product_id.id,
                    'bom_id': line.bom_id.id,
                    'quantity': line.quantity,
                    'currency_rate': line.currency_rate or 1.0,
                })
                line.total_cost_dop = component_temp._explode_bom_recursive(line.bom_id, line.quantity)
                line.total_cost_usd = line.total_cost_dop / (line.currency_rate or 1.0) if line.currency_rate > 0 else 0
            elif line.product_id:
                line.total_cost_dop = line.product_id.standard_price * line.quantity
                line.total_cost_usd = line.total_cost_dop / (line.currency_rate or 1.0) if line.currency_rate > 0 else 0
            else:
                line.total_cost_dop = 0.0
                line.total_cost_usd = 0.0