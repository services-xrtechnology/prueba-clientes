# -*- coding: utf-8 -*-

# Configuración
from . import res_company

# Ventas y Cotizador (Fase 1)
from . import sale_order
from . import sale_order_line
from . import sale_order_line_component

# Proyecto (Fase 2)
from . import project_project

# Inventario
from . import stock_location
from . import stock_picking
from . import stock_move
from . import stock_move_account  # Override para analítica en asientos automáticos
from . import stock_move_line
from . import stock_quant
from . import stock_valuation_layer

# Contabilidad
from . import account_move
from . import account_move_line
from . import account_payment

# Compras
from . import purchase_order
from . import purchase_order_line

# Manufactura
from . import mrp_production
from . import mrp_workorder