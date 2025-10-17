# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ManufacturingWizard(models.TransientModel):
    _name = 'manufacturing.wizard'
    _description = 'Asistente de Creación de Orden de Manufactura'

    project_id = fields.Many2one(
        'project.project',
        string='Proyecto',
        required=True,
        readonly=True
    )

    manufacture_type = fields.Selection([
        ('from_sale', 'Productos de la Orden de Venta'),
        ('from_bom', 'Otros Productos (Manual)')
    ], string='Tipo de Fabricación', default='from_sale', required=True)

    product_id = fields.Many2one(
        'product.product',
        string='Producto a Fabricar',
        required=True,
        help='Producto que se va a fabricar'
    )

    sale_line_id = fields.Many2one(
        'sale.order.line',
        string='Línea de Venta',
        help='Línea de venta de donde se tomarán los componentes'
    )

    sale_line_ids_available = fields.Many2many(
        'sale.order.line',
        string='Líneas Disponibles',
        compute='_compute_sale_line_ids_available',
        help='Líneas de la orden de venta que tienen componentes'
    )

    @api.depends('project_id')
    def _compute_sale_line_ids_available(self):
        """Calcular líneas de venta disponibles con componentes"""
        for wizard in self:
            if wizard.project_id and wizard.project_id.sale_order_id:
                lines = wizard.project_id.sale_order_id.order_line.filtered(
                    lambda l: l.component_ids
                )
                wizard.sale_line_ids_available = lines
            else:
                wizard.sale_line_ids_available = False

    bom_id = fields.Many2one(
        'mrp.bom',
        string='Lista de Materiales',
        help='BoM que se usará para la fabricación'
    )

    product_qty = fields.Float(
        string='Cantidad a Producir',
        default=1.0,
        digits='Product Unit of Measure',
        required=True
    )

    product_uom_id = fields.Many2one(
        'uom.uom',
        string='Unidad de Medida',
        related='product_id.uom_id',
        readonly=True
    )

    date_start = fields.Datetime(
        string='Fecha Planificada',
        default=fields.Datetime.now,
        help='Fecha en que se planea iniciar la producción'
    )

    @api.onchange('manufacture_type')
    def _onchange_manufacture_type(self):
        """Limpiar campos al cambiar tipo"""
        self.product_id = False
        self.sale_line_id = False
        self.bom_id = False

    @api.onchange('sale_line_id')
    def _onchange_sale_line_id(self):
        """Al seleccionar línea de venta, actualizar producto"""
        if self.sale_line_id:
            self.product_id = self.sale_line_id.product_id
            self.product_qty = self.sale_line_id.product_uom_qty

    @api.onchange('product_id')
    def _onchange_product_id(self):
        """Al seleccionar producto en modo BoM, buscar BoM"""
        if self.product_id and self.manufacture_type == 'from_bom':
            # Buscar BoM del producto
            bom = self.env['mrp.bom']._bom_find(self.product_id, picking_type=None, bom_type='normal')[self.product_id]
            self.bom_id = bom.id if bom else False

    def action_create_production(self):
        """Crear orden de manufactura para el proyecto"""
        self.ensure_one()

        if not self.project_id.location_id:
            raise UserError(_('El proyecto no tiene una ubicación de almacén asignada.'))

        # Validar según tipo
        if self.manufacture_type == 'from_sale':
            if not self.sale_line_id or not self.sale_line_id.component_ids:
                raise UserError(_('El producto seleccionado no tiene componentes definidos en la orden de venta.'))
            return self._create_production_from_sale_components()
        else:
            if not self.bom_id:
                raise UserError(
                    _('El producto "%s" no tiene una Lista de Materiales (BoM) configurada.\n\n'
                      'Crea una BoM primero en: Manufactura → Productos → Lista de Materiales') % self.product_id.name
                )
            return self._create_production_from_bom()

    def _create_production_from_bom(self):
        """Crear manufactura con BoM normal (modo tradicional)"""
        production = self.env['mrp.production'].create({
            'product_id': self.product_id.id,
            'product_qty': self.product_qty,
            'product_uom_id': self.product_uom_id.id,
            'bom_id': self.bom_id.id,
            'project_id': self.project_id.id,
            # NO forzar ubicaciones - dejar que Odoo las configure según pasos
            'date_start': self.date_start,
            'origin': f"{self.project_id.project_code}",
            'company_id': self.env.company.id,
        })

        return self._return_production_form(production)

    def _create_production_from_sale_components(self):
        """Crear manufactura desde componentes de la orden de venta (SIN BoM)"""
        # Crear orden de manufactura SIN bom_id
        production = self.env['mrp.production'].create({
            'product_id': self.product_id.id,
            'product_qty': self.product_qty,
            'product_uom_id': self.product_uom_id.id,
            'bom_id': False,  # SIN BoM
            'project_id': self.project_id.id,
            # NO forzar ubicaciones - dejar que Odoo las configure según pasos
            'date_start': self.date_start,
            'origin': f"{self.project_id.project_code} - {self.project_id.sale_order_id.name}",
            'company_id': self.env.company.id,
        })

        # Crear movimientos manualmente desde componentes
        self._create_moves_from_components(production)

        return self._return_production_form(production)

    def _create_moves_from_components(self, production):
        """Crear movimientos de consumo desde componentes de la línea de venta"""
        StockMove = self.env['stock.move']

        for component in self.sale_line_id.component_ids:
            if not component.bom_id:
                continue

            # Por cada línea de la BoM del componente, crear un movimiento de CONSUMO
            for bom_line in component.bom_id.bom_line_ids:
                qty_needed = bom_line.product_qty * component.quantity * self.product_qty

                StockMove.create({
                    'name': f"{production.name} - {bom_line.product_id.name}",
                    'product_id': bom_line.product_id.id,
                    'product_uom_qty': qty_needed,
                    'product_uom': bom_line.product_uom_id.id,
                    'location_id': production.location_src_id.id,  # Dejar que Odoo maneje (Pre-Production en 3 pasos)
                    'location_dest_id': production.location_dest_id.id,  # Production location
                    'raw_material_production_id': production.id,  # Movimiento de consumo
                    'project_id': self.project_id.id,
                    'company_id': self.env.company.id,
                    'state': 'draft',
                })

        # NO crear movimiento de producto terminado - Odoo lo crea automáticamente

    def _return_production_form(self, production):
        """Retornar acción para abrir formulario de la orden creada"""
        return {
            'name': _('Orden de Manufactura - %s') % self.project_id.project_code,
            'type': 'ir.actions.act_window',
            'res_model': 'mrp.production',
            'res_id': production.id,
            'view_mode': 'form',
            'target': 'current',
        }
