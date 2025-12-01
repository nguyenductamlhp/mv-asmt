from odoo import models, fields, api


class SaleApprovalTemplate(models.Model):
    _name = 'sale.approval.template'
    _order = 'sequence'
    _description = 'Sale Approval Template'

    @api.model
    def _get_default_currency(self):
        return self.env.company.currency_id

    name = fields.Char(string='Name', required=True)
    sequence = fields.Integer(string='Sequence')
    template_line_ids = fields.One2many(
        'sale.approval.template.line', 'approval_template_id',
        string='Template Lines')