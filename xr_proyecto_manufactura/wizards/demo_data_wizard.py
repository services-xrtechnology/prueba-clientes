# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class DemoDataWizard(models.TransientModel):
    _name = 'demo.data.wizard'
    _description = 'Wizard para Cargar Datos Demo del Cotizador'

    demo_type = fields.Selection([
        ('simple', 'Demo Simple (Solo estructura básica)'),
        ('completo', 'Demo Completo (Todos los productos)')
    ], string='Tipo de Demo', default='completo', required=True)

    company_id = fields.Many2one(
        'res.company',
        string='Compañía',
        default=lambda self: self.env.company,
        required=True
    )

    def action_load_demo_data(self):
        """Cargar datos de demostración"""
        self.ensure_one()

        # Crear productos y BoMs
        products = self._create_demo_products()

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('✅ Datos Demo Cargados'),
                'message': _(
                    'Se han creado:\n'
                    '- 3 Productos Finales\n'
                    '- 5 Componentes con BoM\n'
                    '- 7 Materiales\n\n'
                    'Puede crear una cotización manualmente y probar el cotizador.'
                ),
                'type': 'success',
                'sticky': False,
            }
        }

    def _create_demo_products(self):
        """Crear estructura completa de productos con BoMs"""
        Product = self.env['product.product']
        Bom = self.env['mrp.bom']
        BomLine = self.env['mrp.bom.line']

        # Categoría
        categ = self.env['product.category'].create({
            'name': 'DEMO - Productos',
        })

        products = {}

        # ========== NIVEL 3: MATERIALES (Materia Prima) ==========

        products['tela_a'] = Product.create({
            'name': 'DEMO - Material Tela A',
            'type': 'product',
            'categ_id': categ.id,
            'standard_price': 500.0,
            'uom_id': self.env.ref('uom.product_uom_meter').id,
            'uom_po_id': self.env.ref('uom.product_uom_meter').id,
            'sale_ok': False,
            'purchase_ok': True,
        })

        products['tela_b'] = Product.create({
            'name': 'DEMO - Material Tela B',
            'type': 'product',
            'categ_id': categ.id,
            'standard_price': 350.0,
            'uom_id': self.env.ref('uom.product_uom_meter').id,
            'uom_po_id': self.env.ref('uom.product_uom_meter').id,
            'sale_ok': False,
            'purchase_ok': True,
        })

        products['hilo'] = Product.create({
            'name': 'DEMO - Material Hilo',
            'type': 'product',
            'categ_id': categ.id,
            'standard_price': 45.0,
            'uom_id': self.env.ref('uom.product_uom_unit').id,
            'uom_po_id': self.env.ref('uom.product_uom_unit').id,
            'sale_ok': False,
            'purchase_ok': True,
        })

        products['relleno'] = Product.create({
            'name': 'DEMO - Material Relleno',
            'type': 'product',
            'categ_id': categ.id,
            'standard_price': 120.0,
            'uom_id': self.env.ref('uom.product_uom_unit').id,
            'uom_po_id': self.env.ref('uom.product_uom_unit').id,
            'sale_ok': False,
            'purchase_ok': True,
        })

        products['cremallera'] = Product.create({
            'name': 'DEMO - Material Cremallera',
            'type': 'product',
            'categ_id': categ.id,
            'standard_price': 35.0,
            'uom_id': self.env.ref('uom.product_uom_unit').id,
            'uom_po_id': self.env.ref('uom.product_uom_unit').id,
            'sale_ok': False,
            'purchase_ok': True,
        })

        products['accesorio_a'] = Product.create({
            'name': 'DEMO - Material Accesorio A',
            'type': 'product',
            'categ_id': categ.id,
            'standard_price': 80.0,
            'uom_id': self.env.ref('uom.product_uom_unit').id,
            'uom_po_id': self.env.ref('uom.product_uom_unit').id,
            'sale_ok': False,
            'purchase_ok': True,
        })

        products['accesorio_b'] = Product.create({
            'name': 'DEMO - Material Accesorio B',
            'type': 'product',
            'categ_id': categ.id,
            'standard_price': 60.0,
            'uom_id': self.env.ref('uom.product_uom_unit').id,
            'uom_po_id': self.env.ref('uom.product_uom_unit').id,
            'sale_ok': False,
            'purchase_ok': True,
        })

        # ========== NIVEL 2: COMPONENTES (Con BoM) ==========

        # Componente #1
        products['componente_1'] = Product.create({
            'name': 'DEMO - Componente #1',
            'type': 'product',
            'categ_id': categ.id,
            'standard_price': 0.0,
            'sale_ok': False,
            'purchase_ok': False,
        })

        bom_1 = Bom.create({
            'product_id': products['componente_1'].id,
            'product_tmpl_id': products['componente_1'].product_tmpl_id.id,
            'product_qty': 1.0,
            'type': 'normal',
            'company_id': self.company_id.id,
        })
        BomLine.create({'bom_id': bom_1.id, 'product_id': products['tela_a'].id, 'product_qty': 0.5})
        BomLine.create({'bom_id': bom_1.id, 'product_id': products['hilo'].id, 'product_qty': 1.0})
        BomLine.create({'bom_id': bom_1.id, 'product_id': products['accesorio_a'].id, 'product_qty': 1.0})

        # Componente #2
        products['componente_2'] = Product.create({
            'name': 'DEMO - Componente #2',
            'type': 'product',
            'categ_id': categ.id,
            'standard_price': 0.0,
            'sale_ok': False,
            'purchase_ok': False,
        })

        bom_2 = Bom.create({
            'product_id': products['componente_2'].id,
            'product_tmpl_id': products['componente_2'].product_tmpl_id.id,
            'product_qty': 1.0,
            'type': 'normal',
            'company_id': self.company_id.id,
        })
        BomLine.create({'bom_id': bom_2.id, 'product_id': products['tela_b'].id, 'product_qty': 0.8})
        BomLine.create({'bom_id': bom_2.id, 'product_id': products['cremallera'].id, 'product_qty': 1.0})
        BomLine.create({'bom_id': bom_2.id, 'product_id': products['hilo'].id, 'product_qty': 1.0})
        BomLine.create({'bom_id': bom_2.id, 'product_id': products['accesorio_b'].id, 'product_qty': 2.0})

        # Componente #3
        products['componente_3'] = Product.create({
            'name': 'DEMO - Componente #3',
            'type': 'product',
            'categ_id': categ.id,
            'standard_price': 0.0,
            'sale_ok': False,
            'purchase_ok': False,
        })

        bom_3 = Bom.create({
            'product_id': products['componente_3'].id,
            'product_tmpl_id': products['componente_3'].product_tmpl_id.id,
            'product_qty': 1.0,
            'type': 'normal',
            'company_id': self.company_id.id,
        })
        BomLine.create({'bom_id': bom_3.id, 'product_id': products['relleno'].id, 'product_qty': 1.0})
        BomLine.create({'bom_id': bom_3.id, 'product_id': products['accesorio_a'].id, 'product_qty': 1.0})
        BomLine.create({'bom_id': bom_3.id, 'product_id': products['accesorio_b'].id, 'product_qty': 1.0})

        # Componente #4
        products['componente_4'] = Product.create({
            'name': 'DEMO - Componente #4',
            'type': 'product',
            'categ_id': categ.id,
            'standard_price': 0.0,
            'sale_ok': False,
            'purchase_ok': False,
        })

        bom_4 = Bom.create({
            'product_id': products['componente_4'].id,
            'product_tmpl_id': products['componente_4'].product_tmpl_id.id,
            'product_qty': 1.0,
            'type': 'normal',
            'company_id': self.company_id.id,
        })
        BomLine.create({'bom_id': bom_4.id, 'product_id': products['tela_a'].id, 'product_qty': 1.0})
        BomLine.create({'bom_id': bom_4.id, 'product_id': products['tela_b'].id, 'product_qty': 0.5})
        BomLine.create({'bom_id': bom_4.id, 'product_id': products['hilo'].id, 'product_qty': 2.0})

        # Componente #5
        products['componente_5'] = Product.create({
            'name': 'DEMO - Componente #5',
            'type': 'product',
            'categ_id': categ.id,
            'standard_price': 0.0,
            'sale_ok': False,
            'purchase_ok': False,
        })

        bom_5 = Bom.create({
            'product_id': products['componente_5'].id,
            'product_tmpl_id': products['componente_5'].product_tmpl_id.id,
            'product_qty': 1.0,
            'type': 'normal',
            'company_id': self.company_id.id,
        })
        BomLine.create({'bom_id': bom_5.id, 'product_id': products['relleno'].id, 'product_qty': 2.0})
        BomLine.create({'bom_id': bom_5.id, 'product_id': products['cremallera'].id, 'product_qty': 1.0})
        BomLine.create({'bom_id': bom_5.id, 'product_id': products['accesorio_a'].id, 'product_qty': 1.0})

        # ========== NIVEL 1: PRODUCTOS FINALES ==========

        products['final_1'] = Product.create({
            'name': 'DEMO - Producto Final Cliente #1',
            'type': 'product',
            'categ_id': categ.id,
            'list_price': 0.0,
            'standard_price': 0.0,
            'sale_ok': True,
            'purchase_ok': False,
        })

        products['final_2'] = Product.create({
            'name': 'DEMO - Producto Final Cliente #2',
            'type': 'product',
            'categ_id': categ.id,
            'list_price': 0.0,
            'standard_price': 0.0,
            'sale_ok': True,
            'purchase_ok': False,
        })

        products['final_3'] = Product.create({
            'name': 'DEMO - Producto Final Cliente #3',
            'type': 'product',
            'categ_id': categ.id,
            'list_price': 0.0,
            'standard_price': 0.0,
            'sale_ok': True,
            'purchase_ok': False,
        })

        return products