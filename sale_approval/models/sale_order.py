from lxml import etree

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    approval_template_id = fields.Many2one(
        'sale.approval.template',
        string='Aproval Template',
        copy=False)
    approval_line_ids = fields.One2many(
        'sale.approval.line', 'order_id',
        string='Aproval Lines', readonly=True,
        copy=False)
    approval_group_ids = fields.Many2many(
        'res.groups', 'sale_order_approval_group_rel',
        'order_id', 'group_id', string='Approval Groups',
        copy=False)
    approval_state = fields.Selection(
        [
            ('none', 'None'),
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected')
        ], string='Approval State',
        compute='_compute_order_approval_state', store=True,
        copy=False)
    approval_requested = fields.Boolean(default=False, copy=False)
    button_show = fields.Selection(
        [
            ('approve_only', 'Approve Only'),
            ('reject_only', 'Rejected Only'),
            ('both', 'Both'),
            ('none', 'None')
        ], string='Button Show',
        compute='_compute_button_show')
    total_cost = fields.Float(
        string='Total Cost', store=True,
        compute='_compute_total_cost')

    @api.constrains('state')
    def _check_state(self):
        for order in self:
            if order.state in ['sent', 'sale']\
                and order.approval_state != 'approved':
                raise UserError(
                    f'Order {order.name} is not approved!')

    @api.depends('order_line', 'order_line.cost')
    def _compute_total_cost(self):
        for order in self:
            order.total_cost = sum([
                line.cost
                for line in order.order_line
            ])

    def _compute_button_show(self):
        user = self.env.user
        for order in self:
            if order.state not in ['draft'] or not order.approval_requested:
                order.button_show = 'none'
            else:
                show_approve = False
                show_reject = False
                is_approver = any([
                    line.is_approver(user)
                    for line in order.approval_line_ids])
                approved_users = order.mapped(
                    'approval_line_ids.approved_user_ids')
                rejected_users = order.mapped(
                    'approval_line_ids.rejected_user_ids')
                show_approve = is_approver and user not in approved_users
                show_reject = is_approver and user not in rejected_users
                if show_approve and show_reject:
                    order.button_show = 'both'
                elif show_approve and not show_reject:
                    order.button_show = 'approve_only'
                elif show_reject and not show_approve:
                    order.button_show = 'reject_only'
                else:
                    order.button_show = 'none'

    # @api.depends('total_cost', 'amount_total', 'state')
    def _compute_approval(self):
        for order in self:
            if order.state != 'draft':
                # keep approval value as is
                order.approval_template_id = order.approval_template_id
                continue
            if not order.order_line:
                order.approval_template_id = False
                continue
            total_cost_150 = order.total_cost * 1.5
            if total_cost_150 < order.amount_total:
                order.approval_template_id = False
            else:
                if order.total_cost > order.amount_total:
                    template_3_level = self.env.ref(
                        'sale_approval.approval_template_3_level',
                        raise_if_not_found=False)
                    order.approval_template_id = template_3_level \
                        and template_3_level.id or False
                else:
                    template_1_level = self.env.ref(
                        'sale_approval.approval_template_1_level',
                        raise_if_not_found=False)
                    order.approval_template_id = template_1_level \
                        and template_1_level.id or False
            if not order.approval_template_id:
                order.approval_state = 'approved'
                order.message_post(
                    body=f'Order {order.name} is approved automatically',
                    message_type='comment')
                continue
            order.approval_line_ids.unlink()
            vals = [(5, 0, 0)]
            for line in order.approval_template_id.template_line_ids:
                vals.append((0, 0, {
                    'level': line.level,
                    'group_ids': [(6, 0, line.group_ids.ids)]
                }))
            order.approval_line_ids = vals
            order.approval_group_ids = [
                (6, 0, order.mapped('approval_line_ids.group_ids').ids)]

    @api.depends('approval_line_ids','approval_line_ids.approval_state')
    def _compute_order_approval_state(self):
        for order in self:
            if not order.approval_line_ids:
                order.approval_state = 'none'
            elif 'rejected' in order.mapped('approval_line_ids.approval_state'):
                order.approval_state = 'rejected'
            elif all([
                    line.approval_state == 'approved'
                    for line in order.approval_line_ids]):
                order.approval_state = 'approved'
            else:
                order.approval_state = 'pending'

    def action_approve_order(self):
        user = self.env.user
        for order in self:
            for line in order.approval_line_ids:
                if line.is_approver(user) and (
                            user.id in line.approved_user_ids.ids
                            or user.id in line.rejected_user_ids.ids
                            or line.approval_state == 'pending'):
                    line.write({
                        'approved_user_ids': [(4, user.id)],
                        'rejected_user_ids': [(3, user.id)],
                    })
                    order.message_post(
                        body=f'Order {order.name} is approved by {user.name}',
                        message_type='comment')

    def button_approve(self):
        self.action_approve_order()

    def action_reject_order(self):
        user = self.env.user
        for order in self:
            for line in order.approval_line_ids:
                if line.is_approver(user) and (
                            user.id in line.approved_user_ids.ids
                            or user.id in line.rejected_user_ids.ids
                            or line.approval_state == 'pending'):
                    line.write({
                        'approved_user_ids': [(3, user.id)],
                        'rejected_user_ids': [(4, user.id)],
                    })
                    order.message_post(
                        body=f'Order {order.name} is rejected by {user.name}',
                        message_type='comment')

    def button_reject(self):
        self.action_reject_order()

    def button_request_approval(self):
        self.write({
            'approval_requested': True
        })
        self._compute_approval()

    def action_quotation_send(self):
        self.ensure_one()
        if self.approval_state != 'approved':
            raise UserError(f'Order {self.name} is not approved')
        return super().action_quotation_send()

    def button_reset_approval(self):
        '''
        If order is rejected, set order's state back to draft
        and reset approval data
        '''
        reset_orders = self.filtered(lambda o: o.state not in ['sent', 'sale'])
        reset_orders.mapped('approval_line_ids').unlink()
        reset_orders.write({
            'state': 'draft',
            'approval_state': 'none',
            'approval_requested': False,
            'approval_template_id': False
        })

    def get_locked_fields(self):
        return ['partner_id', 'order_line', 'payment_term_id']

    def write(self, vals):
        res = super().write(vals)
        locked_fields = self.get_locked_fields()
        for order in self:
            if order.approval_requested or order.approval_state == 'approved':
                denied_fields = set(vals.keys()) & set(locked_fields)
                if denied_fields:
                    raise UserError(
                        f'Updating order {order.name} is restricted')
        return res