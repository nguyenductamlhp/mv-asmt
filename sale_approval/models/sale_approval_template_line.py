from odoo import models, fields, api
from odoo.exceptions import UserError


class SaleApprovalTemplateLine(models.Model):
    _name = 'sale.approval.template.line'
    _description = 'Sale Approval Template Line'

    approval_template_id = fields.Many2one('sale.approval.template',
        string='Approval Template', required=True, ondelete='cascade')
    level = fields.Integer(string='Level')
    group_ids = fields.Many2many(
        'res.groups', 'sale_approval_template_group_rel',
        'template_id', 'group_id', string='Groups')
