from odoo import models, fields, api


class SaleApprovalLine(models.Model):
    _name = 'sale.approval.line'
    _description = 'Sale Approval Line'
    _order = 'level asc'

    order_id = fields.Many2one('sale.order', string='Sale Order', required=True)
    level = fields.Integer(string='Level')
    group_ids = fields.Many2many(
        'res.groups', 'sale_approval_line_group_rel',
        'template_id', 'group_id', string='Groups')
    approved_user_ids = fields.Many2many(
        'res.users', 'approved_user_user_rel',
        'approval_line_id', 'user_id', string='Approved Users')
    rejected_user_ids = fields.Many2many(
        'res.users', 'rejected_user_user_rel',
        'approval_line_id', 'user_id', string='Rejected Users')
    approval_state = fields.Selection(
        [
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected')
        ], string='Approval State', store=True,
        compute='compute_line_approval_state')

    @api.depends('approved_user_ids', 'rejected_user_ids')
    def compute_line_approval_state(self):
        '''
        Rejected if any user reject this level
        '''
        for line in self:
            if len(line.rejected_user_ids) > 0:
                line.approval_state = 'rejected'
            elif len(line.approved_user_ids) > 0:
                line.approval_state = 'approved'
            else:
                line.approval_state = 'pending'

    def is_approver(self, user=None):
        '''
        Return True if @user is approver of this line, else False
        Default user is current user
        '''
        self.ensure_one()
        if not user:
            user = self.env.user
        return user.id in self.mapped('group_ids.users').ids
