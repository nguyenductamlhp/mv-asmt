# -*- coding: utf-8 -*-
{
    'name': "Sale Approval",
    'summary': """
        Module Sale Approval is used for approving sale order in multi
        level, base on total amount and cost""",
    'description': """
        Module Sale Approval is used for approving sale order in multi
        level, base on total amount and cost
    """,
    'author': "nguyenductamlhp",
    'website': "https://github.com/nguyenductamlhp/mvla",
    'category': 'Sales',
    'version': '18.0.1.0',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'sale_management', 'sales_team'],

    'data': [
        'data/sale_approval_template_data.xml',
        'security/ir.model.access.csv',
        'views/sale_approval_template_views.xml',
        'views/sale_order_views.xml',
    ],
    'demo': [
    ],
}
