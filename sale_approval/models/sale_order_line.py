from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    cost = fields.Monetary(
        string='Cost',
        compute='compute_order_line_cost', store=True)

    @api.depends('product_id', 'product_uom_qty')
    def compute_order_line_cost(self):
        for line in self:
            if not line.product_id:
                line.cost = 0.0
            else:
                line.cost = \
                    line.product_uom_qty * line.product_id.standard_price

    def get_locked_fields(self):
        return [
            'product_tmpl_id', 'product_id', 'product_uom_qty',
            'price_unit', 'tax_id', 'uom_id', 'customer_lead']

    def write(self, vals):
        res = super().write(vals)
        locked_fields = self.get_locked_fields()
        for line in self:
            order = line.order_id
            if order.approval_requested or order.approval_state == 'approved':
                denied_fields = set(vals.keys()) & set(locked_fields)
                if denied_fields:
                    raise UserError(
                        f'Updating order {order.name} is restricted')
        return res
