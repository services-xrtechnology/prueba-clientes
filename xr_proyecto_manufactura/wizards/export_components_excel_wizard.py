# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
import base64
from io import BytesIO
import json


class ExportComponentsExcelWizard(models.TransientModel):
    _name = 'export.components.excel.wizard'
    _description = 'Exportar Detalle de Componentes a Excel'

    order_id = fields.Many2one(
        'sale.order',
        string='Orden de Venta',
        required=True,
        readonly=True
    )

    excel_file = fields.Binary(
        string='Archivo Excel',
        readonly=True
    )
    excel_filename = fields.Char(
        string='Nombre de Archivo',
        readonly=True
    )

    state = fields.Selection([
        ('draft', 'Configuración'),
        ('done', 'Generado')
    ], default='draft')

    def action_generate_excel(self):
        """Generar archivo Excel con detalle de componentes"""
        self.ensure_one()

        try:
            import xlsxwriter
        except ImportError:
            raise UserError(_('La librería xlsxwriter no está instalada. Ejecute: pip install xlsxwriter'))

        if not self.order_id.has_lines_with_components:
            raise UserError(_('Esta orden no tiene líneas con componentes definidos.'))

        # Crear archivo Excel en memoria
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        # Definir formatos
        header_format = workbook.add_format({
            'bold': True,
            'font_size': 14,
            'bg_color': '#2c3e50',
            'font_color': 'white',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1
        })

        title_format = workbook.add_format({
            'bold': True,
            'font_size': 12,
            'bg_color': '#3b82f6',
            'font_color': 'white',
            'align': 'left',
            'valign': 'vcenter',
            'border': 1
        })

        component_header_format = workbook.add_format({
            'bold': True,
            'font_size': 11,
            'bg_color': '#eff6ff',
            'font_color': '#1e293b',
            'align': 'left',
            'border': 1
        })

        table_header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#f8fafb',
            'font_color': '#64748b',
            'align': 'center',
            'border': 1
        })

        material_format = workbook.add_format({
            'align': 'left',
            'border': 1
        })

        number_format = workbook.add_format({
            'align': 'right',
            'num_format': '#,##0.00',
            'border': 1
        })

        currency_format = workbook.add_format({
            'align': 'right',
            'num_format': '$#,##0.00',
            'border': 1,
            'font_color': '#3b82f6',
            'bold': True
        })

        total_format = workbook.add_format({
            'bold': True,
            'align': 'right',
            'num_format': '$#,##0.00',
            'bg_color': '#eff6ff',
            'border': 1,
            'font_size': 11
        })

        # Crear hoja
        worksheet = workbook.add_worksheet('Detalle de Componentes')
        worksheet.set_column('A:A', 40)
        worksheet.set_column('B:B', 12)
        worksheet.set_column('C:C', 15)
        worksheet.set_column('D:D', 15)

        row = 0

        # Título principal
        worksheet.merge_range(row, 0, row, 3, f'DETALLE DE COMPONENTES Y MATERIALES', header_format)
        row += 1
        worksheet.merge_range(row, 0, row, 3, f'Orden: {self.order_id.name}', title_format)
        row += 2

        # Iterar sobre líneas con componentes
        for line in self.order_id.order_line:
            if not line.has_components:
                continue

            # Header de línea
            worksheet.merge_range(row, 0, row, 3,
                f'LÍNEA: {line.product_id.name} (Cantidad: {line.product_uom_qty:.2f} {line.product_uom.name})',
                title_format)
            row += 1

            # Resumen de línea
            worksheet.write(row, 0, 'Costo Unitario:', material_format)
            worksheet.write(row, 1, line.total_cost_usd, currency_format)
            worksheet.write(row, 2, 'Precio Unitario:', material_format)
            worksheet.write(row, 3, line.price_unit, currency_format)
            row += 1

            worksheet.write(row, 0, 'Margen:', material_format)
            worksheet.write(row, 1, f"{line.profit_margin:.2f}%", material_format)
            worksheet.write(row, 2, 'Total Línea:', material_format)
            worksheet.write(row, 3, line.price_subtotal, total_format)
            row += 2

            # Componentes de esta línea
            for comp_idx, component in enumerate(line.component_ids, 1):
                # Header del componente
                worksheet.merge_range(row, 0, row, 3,
                    f'Componente #{comp_idx}: {component.product_id.name} (× {component.quantity:.2f})',
                    component_header_format)
                row += 1

                # Headers de tabla de materiales
                worksheet.write(row, 0, 'Material', table_header_format)
                worksheet.write(row, 1, 'Cantidad', table_header_format)
                worksheet.write(row, 2, 'Costo Unit USD', table_header_format)
                worksheet.write(row, 3, 'Costo Total USD', table_header_format)
                row += 1

                # Explotar materiales del componente
                if component.materials_detail:
                    try:
                        explosion_tree = json.loads(component.materials_detail)
                        row = self._write_materials_to_excel(
                            worksheet, explosion_tree, row,
                            material_format, number_format, currency_format, level=0
                        )
                    except:
                        pass

                # Subtotal del componente
                worksheet.write(row, 2, 'SUBTOTAL COMPONENTE:', material_format)
                worksheet.write(row, 3, component.total_cost_usd, total_format)
                row += 2

            row += 1  # Espacio entre líneas

        # Guardar archivo
        workbook.close()
        excel_data = output.getvalue()

        self.write({
            'excel_file': base64.b64encode(excel_data),
            'excel_filename': f'Componentes_{self.order_id.name}.xlsx',
            'state': 'done'
        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'export.components.excel.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def _write_materials_to_excel(self, worksheet, tree, row, material_format, number_format, currency_format, level=0):
        """Escribir materiales recursivamente en Excel"""
        indent = '  ' * level

        # Materiales directos
        if tree.get('materials'):
            for mat in tree['materials']:
                worksheet.write(row, 0, f"{indent}{mat['name']}", material_format)
                worksheet.write(row, 1, mat['quantity'], number_format)
                worksheet.write(row, 2, mat['cost_usd'] / mat['quantity'] if mat['quantity'] > 0 else 0, currency_format)
                worksheet.write(row, 3, mat['cost_usd'], currency_format)
                row += 1

        # Operaciones
        if tree.get('operations'):
            for op in tree['operations']:
                worksheet.write(row, 0, f"{indent}⚙️ {op['name']}", material_format)
                worksheet.write(row, 1, f"{op['hours']:.2f} hrs", material_format)
                worksheet.write(row, 2, '', material_format)
                worksheet.write(row, 3, op['cost_usd'], currency_format)
                row += 1

        # Sub-productos (recursivo)
        if tree.get('children'):
            for child in tree['children']:
                # Header del sub-producto
                worksheet.write(row, 0, f"{indent}↳ {child['product']} (× {child['quantity']:.2f})",
                    workbook.add_format({'italic': True, 'bg_color': '#fafbfc', 'border': 1}))
                worksheet.write(row, 1, '', material_format)
                worksheet.write(row, 2, '', material_format)
                worksheet.write(row, 3, '', material_format)
                row += 1

                # Materiales del hijo (recursión)
                row = self._write_materials_to_excel(
                    worksheet, child, row,
                    material_format, number_format, currency_format, level + 1
                )

        return row

    def action_download(self):
        """Descargar el archivo Excel generado"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/export.components.excel.wizard/{self.id}/excel_file/{self.excel_filename}?download=true',
            'target': 'self',
        }