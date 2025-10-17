# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
from collections import defaultdict


class PurchaseExplosionWizard(models.TransientModel):
    _name = 'purchase.explosion.wizard'
    _description = 'Asistente de Explosión de Materiales para Compras'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        required=True,
        readonly=True
    )

    purchase_order_id = fields.Many2one(
        'purchase.order',
        string='Orden de Compra',
        help='Orden de compra a la que se agregarán las líneas seleccionadas'
    )

    line_ids = fields.One2many(
        'purchase.explosion.wizard.line',
        'wizard_id',
        string='Materiales a Comprar'
    )

    total_lines = fields.Integer(
        string='Total Materiales',
        compute='_compute_totals'
    )

    selected_lines = fields.Integer(
        string='Seleccionados',
        compute='_compute_totals'
    )

    @api.depends('line_ids', 'line_ids.selected', 'line_ids.qty_to_purchase')
    def _compute_totals(self):
        for wizard in self:
            wizard.total_lines = len(wizard.line_ids)
            wizard.selected_lines = len(wizard.line_ids.filtered('selected'))

    @api.model
    def default_get(self, fields_list):
        """Inicializar wizard con explosión automática de materiales"""
        res = super().default_get(fields_list)

        project_id = self.env.context.get('default_project_id')
        if not project_id:
            raise UserError(_('No se especificó un proyecto.'))

        project = self.env['project.project'].browse(project_id)
        if not project.sale_order_id:
            raise UserError(_('El proyecto no tiene una orden de venta asociada.'))

        # Explosión de materiales
        materials = self._explode_materials(project)

        if not materials:
            raise UserError(
                _('No se encontraron materiales para comprar.\n\n'
                  'Posibles causas:\n'
                  '• La orden de venta no tiene líneas con componentes definidos\n'
                  '• Los componentes no tienen listas de materiales (BoM)\n'
                  '• Verifica que los productos tengan BoM configuradas')
            )

        # Crear líneas del wizard
        lines = []
        for product_id, data in materials.items():
            product = self.env['product.product'].browse(product_id)

            # Calcular stock disponible
            stock_general = self._get_stock_qty(product, project.warehouse_id.lot_stock_id)
            stock_project = self._get_stock_qty(product, project.location_id) if project.location_id else 0.0

            qty_to_purchase = max(0, data['qty_needed'] - stock_general - stock_project)

            # Buscar proveedor preferido
            supplier = self._get_preferred_supplier(product)

            lines.append((0, 0, {
                'product_id': product_id,
                'qty_needed': data['qty_needed'],
                'stock_general': stock_general,
                'stock_project': stock_project,
                'qty_to_purchase': qty_to_purchase,
                'supplier_id': supplier.id if supplier else False,
                'selected': qty_to_purchase > 0,  # Auto-seleccionar si falta comprar
            }))

        res['line_ids'] = lines
        return res

    def _explode_materials(self, project):
        """
        Explosión recursiva de materiales desde componentes de la orden de venta
        Retorna: {product_id: {'qty_needed': float}}
        """
        materials = defaultdict(lambda: {'qty_needed': 0.0})

        sale_order = project.sale_order_id
        if not sale_order:
            return materials

        # Recorrer todas las líneas de venta
        for sale_line in sale_order.order_line:
            if not sale_line.component_ids:
                continue

            # Recorrer componentes de la línea
            for component in sale_line.component_ids:
                self._explode_component(component, materials, sale_line.product_uom_qty)

        return materials

    def _explode_component(self, component, materials, parent_qty=1.0):
        """
        Explosión recursiva de un componente
        """
        # Cantidad efectiva = cantidad del componente * cantidad del padre
        effective_qty = component.quantity * parent_qty

        # Si el componente tiene BoM, explotar sus materiales
        if component.bom_id:
            for bom_line in component.bom_id.bom_line_ids:
                product = bom_line.product_id
                qty_per_unit = bom_line.product_qty
                total_qty = qty_per_unit * effective_qty

                # Acumular cantidad necesaria
                materials[product.id]['qty_needed'] += total_qty

                # Si el material también tiene BoM (sub-explosión), explotar recursivamente
                sub_bom = self.env['mrp.bom'].search([
                    ('product_id', '=', product.id),
                    ('type', '=', 'normal')
                ], limit=1)

                if sub_bom:
                    for sub_line in sub_bom.bom_line_ids:
                        sub_product = sub_line.product_id
                        sub_qty = sub_line.product_qty * total_qty
                        materials[sub_product.id]['qty_needed'] += sub_qty

    def _get_stock_qty(self, product, location):
        """Obtener cantidad en stock de un producto en una ubicación"""
        quant = self.env['stock.quant'].search([
            ('product_id', '=', product.id),
            ('location_id', '=', location.id)
        ])
        return sum(quant.mapped('quantity'))

    def _get_preferred_supplier(self, product):
        """Obtener proveedor preferido de un producto"""
        # Buscar en seller_ids del producto
        if product.seller_ids:
            return product.seller_ids[0].partner_id
        return False

    # ========== ACTIONS ==========

    def action_add_lines_to_purchase(self):
        """Agregar líneas seleccionadas a la orden de compra actual"""
        self.ensure_one()

        if not self.purchase_order_id:
            raise UserError(_('No se especificó una orden de compra destino.'))

        selected_lines = self.line_ids.filtered('selected')
        if not selected_lines:
            raise UserError(_('Debes seleccionar al menos un material para agregar.'))

        # Agregar líneas a la orden de compra
        for line in selected_lines:
            self.env['purchase.order.line'].create({
                'order_id': self.purchase_order_id.id,
                'product_id': line.product_id.id,
                'product_qty': line.qty_to_purchase,
                'product_uom': line.product_id.uom_po_id.id,
                'price_unit': line.last_price or 0.0,
                'date_planned': fields.Datetime.now(),
            })

        # Mensaje de éxito
        message = _('Se agregaron %s líneas a la requisición.') % len(selected_lines)

        # Cerrar wizard y volver a la OC
        return {'type': 'ir.actions.act_window_close'}

    def action_select_all(self):
        """Seleccionar todos los materiales"""
        self.line_ids.write({'selected': True})

    def action_deselect_all(self):
        """Deseleccionar todos los materiales"""
        self.line_ids.write({'selected': False})


class PurchaseExplosionWizardLine(models.TransientModel):
    _name = 'purchase.explosion.wizard.line'
    _description = 'Línea de Material a Comprar'

    wizard_id = fields.Many2one(
        'purchase.explosion.wizard',
        required=True,
        ondelete='cascade'
    )

    selected = fields.Boolean(
        string='Comprar',
        default=True,
        help='Marcar para incluir este material en las órdenes de compra'
    )

    product_id = fields.Many2one(
        'product.product',
        string='Material',
        required=True
    )

    qty_needed = fields.Float(
        string='Necesario',
        digits='Product Unit of Measure',
        help='Cantidad total necesaria según explosión de componentes'
    )

    stock_general = fields.Float(
        string='Stock General',
        digits='Product Unit of Measure',
        help='Cantidad disponible en almacén general'
    )

    stock_project = fields.Float(
        string='Stock Proyecto',
        digits='Product Unit of Measure',
        help='Cantidad ya disponible en ubicación del proyecto'
    )

    qty_to_purchase = fields.Float(
        string='A Comprar',
        digits='Product Unit of Measure',
        help='Cantidad sugerida a comprar = Necesario - Stock disponible'
    )

    product_uom_id = fields.Many2one(
        'uom.uom',
        related='product_id.uom_po_id',
        string='Unidad',
        readonly=True
    )

    supplier_id = fields.Many2one(
        'res.partner',
        string='Proveedor',
        domain="[('is_company', '=', True)]",
        help='Proveedor al que se comprará este material'
    )

    last_price = fields.Float(
        string='Último Precio',
        compute='_compute_last_price',
        digits='Product Price',
        help='Último precio de compra a este proveedor'
    )

    currency_id = fields.Many2one(
        'res.currency',
        related='supplier_id.property_purchase_currency_id',
        string='Moneda'
    )

    @api.depends('product_id', 'supplier_id')
    def _compute_last_price(self):
        """Buscar último precio de compra del producto al proveedor"""
        for line in self:
            if line.product_id and line.supplier_id:
                # Buscar última línea de compra de este producto a este proveedor
                last_pol = self.env['purchase.order.line'].search([
                    ('product_id', '=', line.product_id.id),
                    ('partner_id', '=', line.supplier_id.id),
                    ('state', 'in', ['purchase', 'done'])
                ], order='date_planned desc', limit=1)

                line.last_price = last_pol.price_unit if last_pol else 0.0
            else:
                line.last_price = 0.0

    @api.onchange('supplier_id')
    def _onchange_supplier_id(self):
        """Al cambiar proveedor, actualizar último precio"""
        self._compute_last_price()
