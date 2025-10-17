# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SaleOrderLineComponent(models.Model):
    _name = 'sale.order.line.component'
    _description = 'Componente de Línea de Venta'
    _order = 'sequence, id'
    _rec_name = 'product_id'

    # Relación con línea de venta
    order_line_id = fields.Many2one(
        'sale.order.line',
        string='Línea de Venta',
        required=True,
        ondelete='cascade',
        index=True
    )

    # Datos del componente
    product_id = fields.Many2one(
        'product.product',
        string='Producto Componente',
        required=True,
        ondelete='restrict',
        domain="[('bom_ids', '!=', False), ('sale_ok', '=', False)]",
        help='Componente con Lista de Materiales (productos finales excluidos)'
    )
    bom_id = fields.Many2one(
        'mrp.bom',
        string='Lista de Materiales (BoM)',
        compute='_compute_bom_id',
        store=True,
        help='BoM del producto (auto-llenado)'
    )
    quantity = fields.Float(
        string='Cantidad',
        default=1.0,
        required=True,
        digits='Product Unit of Measure'
    )
    uom_id = fields.Many2one(
        'uom.uom',
        string='Unidad de Medida',
        related='product_id.uom_id',
        store=True,
        readonly=True
    )
    sequence = fields.Integer(
        string='Secuencia',
        default=10,
        help='Orden de visualización'
    )

    # Moneda y tasa de cambio
    company_id = fields.Many2one(
        'res.company',
        string='Compañía',
        related='order_line_id.company_id',
        store=True,
        readonly=True
    )
    company_currency_id = fields.Many2one(
        'res.currency',
        string='Moneda Compañía (DOP)',
        related='company_id.currency_id',
        store=True,
        readonly=True
    )
    order_currency_id = fields.Many2one(
        'res.currency',
        string='Moneda Orden (USD)',
        related='order_line_id.currency_id',
        store=True,
        readonly=True
    )
    currency_rate = fields.Float(
        string='Tasa de Cambio (DOP/USD)',
        digits=(12, 4),
        required=True,
        help='Tasa usada para convertir DOP a USD'
    )

    # Costos calculados (explotando BoM recursivamente)
    total_cost_dop = fields.Float(
        string='Costo Total (DOP)',
        compute='_compute_costs_from_bom',
        store=True,
        digits='Product Price',
        help='Costo total explotando BoM recursivamente en DOP'
    )
    total_cost_usd = fields.Float(
        string='Costo Total (USD)',
        compute='_compute_costs_usd',
        store=True,
        digits='Product Price',
        help='Costo total en USD'
    )

    # Desglose detallado (para mostrar en HTML)
    materials_detail = fields.Text(
        string='Detalle de Materiales',
        compute='_compute_bom_explosion_details',
        store=True,
        help='JSON con desglose de materiales explotados'
    )

    # ========== COMPUTED FIELDS ==========

    @api.depends('product_id')
    def _compute_bom_id(self):
        """Auto-llenar BoM desde el producto"""
        for component in self:
            if component.product_id:
                bom = self.env['mrp.bom'].search([
                    ('product_id', '=', component.product_id.id),
                    '|', ('company_id', '=', False), ('company_id', '=', component.company_id.id)
                ], limit=1)
                component.bom_id = bom
            else:
                component.bom_id = False

    @api.depends('bom_id', 'quantity', 'product_id.standard_price')
    def _compute_costs_from_bom(self):
        """Calcular costos explotando BoM recursivamente"""
        for component in self:
            if component.bom_id:
                # Explotar BoM de forma recursiva
                component.total_cost_dop = component._explode_bom_recursive(
                    component.bom_id,
                    component.quantity
                )
            elif component.product_id:
                # Producto sin BoM, usar standard_price
                component.total_cost_dop = component.product_id.standard_price * component.quantity
            else:
                component.total_cost_dop = 0.0

    @api.depends('total_cost_dop', 'currency_rate')
    def _compute_costs_usd(self):
        """Convertir costos a USD"""
        for component in self:
            if component.currency_rate > 0:
                component.total_cost_usd = component.total_cost_dop / component.currency_rate
            else:
                component.total_cost_usd = 0.0

    @api.depends('bom_id', 'quantity')
    def _compute_bom_explosion_details(self):
        """Generar desglose detallado de la explosión de BoM"""
        import json
        for component in self:
            if component.bom_id:
                details = component._get_bom_explosion_tree(
                    component.bom_id,
                    component.quantity,
                    level=0
                )
                component.materials_detail = json.dumps(details, ensure_ascii=False)
            else:
                component.materials_detail = json.dumps({
                    'product': component.product_id.name,
                    'cost_dop': component.product_id.standard_price * component.quantity,
                    'children': []
                }, ensure_ascii=False)

    # ========== UTILITY METHODS ==========

    def _explode_bom_recursive(self, bom, quantity, accumulated_qty=1.0):
        """
        Explotar BoM de forma recursiva y retornar costo total en DOP

        :param bom: mrp.bom record
        :param quantity: cantidad del producto
        :param accumulated_qty: cantidad acumulada (para recursión)
        :return: float costo total en DOP
        """
        self.ensure_one()
        total_cost_dop = 0.0

        # Factor de cantidad de la BoM
        bom_qty_factor = quantity / (bom.product_qty or 1.0)

        # Procesar materiales de la BoM
        for line in bom.bom_line_ids:
            material = line.product_id
            qty_needed = line.product_qty * bom_qty_factor * accumulated_qty

            # Si el material tiene su propia BoM, explotar recursivamente
            material_bom = self.env['mrp.bom'].search([
                ('product_id', '=', material.id),
                '|', ('company_id', '=', False), ('company_id', '=', self.company_id.id)
            ], limit=1)

            if material_bom:
                # Recursión: explotar la BoM del material
                child_cost = self._explode_bom_recursive(
                    material_bom,
                    qty_needed,
                    1.0
                )
                total_cost_dop += child_cost
            else:
                # Material sin BoM: usar standard_price
                total_cost_dop += material.standard_price * qty_needed

        # Procesar operaciones (mano de obra)
        for operation in bom.operation_ids:
            hours = (operation.time_cycle_manual / 60.0) * bom_qty_factor * accumulated_qty
            cost_per_hour = operation.workcenter_id.costs_hour or 0.0
            total_cost_dop += hours * cost_per_hour

        return total_cost_dop

    def _get_bom_explosion_tree(self, bom, quantity, level=0):
        """
        Generar árbol de explosión de BoM para visualización

        :param bom: mrp.bom record
        :param quantity: cantidad del producto
        :param level: nivel de profundidad
        :return: dict con estructura de árbol
        """
        self.ensure_one()
        bom_qty_factor = quantity / (bom.product_qty or 1.0)

        tree = {
            'product': bom.product_id.name,
            'quantity': quantity,
            'level': level,
            'materials': [],
            'operations': [],
            'children': []
        }

        # Materiales
        for line in bom.bom_line_ids:
            material = line.product_id
            qty_needed = line.product_qty * bom_qty_factor

            material_bom = self.env['mrp.bom'].search([
                ('product_id', '=', material.id),
                '|', ('company_id', '=', False), ('company_id', '=', self.company_id.id)
            ], limit=1)

            if material_bom:
                # Material con BoM: recursión
                child_tree = self._get_bom_explosion_tree(material_bom, qty_needed, level + 1)
                tree['children'].append(child_tree)
            else:
                # Material simple
                tree['materials'].append({
                    'name': material.name,
                    'quantity': qty_needed,
                    'cost_dop': material.standard_price * qty_needed,
                    'cost_usd': (material.standard_price * qty_needed) / self.currency_rate if self.currency_rate > 0 else 0,
                })

        # Operaciones
        for operation in bom.operation_ids:
            hours = (operation.time_cycle_manual / 60.0) * bom_qty_factor
            cost_per_hour = operation.workcenter_id.costs_hour or 0.0
            cost_dop = hours * cost_per_hour

            tree['operations'].append({
                'name': operation.name,
                'hours': hours,
                'cost_dop': cost_dop,
                'cost_usd': cost_dop / self.currency_rate if self.currency_rate > 0 else 0,
            })

        return tree

    # ========== CONSTRAINTS ==========

    @api.constrains('quantity')
    def _check_quantity(self):
        """Validar que cantidad sea positiva"""
        for component in self:
            if component.quantity <= 0:
                raise ValidationError(_('La cantidad debe ser mayor a 0.'))

    @api.constrains('currency_rate')
    def _check_currency_rate(self):
        """Validar que tasa de cambio sea positiva"""
        for component in self:
            if component.currency_rate <= 0:
                raise ValidationError(_('La tasa de cambio debe ser mayor a 0.'))