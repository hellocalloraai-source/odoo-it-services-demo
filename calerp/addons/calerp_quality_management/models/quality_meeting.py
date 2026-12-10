from odoo import fields, models


class CalerpQualityMeeting(models.Model):
    _name = "calerp.quality.meeting"
    _description = "Quality Meeting"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date desc, id desc"

    name = fields.Char(required=True, default="Quality meeting")
    date = fields.Date(default=fields.Date.context_today, required=True)
    status = fields.Selection([("open", "Open"), ("closed", "Closed")], default="open", required=True, tracking=True)
    attendee_ids = fields.Many2many("res.users", string="Attendees")
    agenda_ids = fields.One2many("calerp.quality.meeting.agenda", "meeting_id", string="Agenda", copy=True)
    minute_ids = fields.One2many("calerp.quality.meeting.minute", "meeting_id", string="Minutes")

    def action_close(self):
        self.write({"status": "closed"})

    def action_reopen(self):
        self.write({"status": "open"})


class CalerpQualityMeetingAgenda(models.Model):
    _name = "calerp.quality.meeting.agenda"
    _description = "Quality Meeting Agenda Item"
    _order = "sequence, id"

    meeting_id = fields.Many2one("calerp.quality.meeting", required=True, ondelete="cascade")
    sequence = fields.Integer(default=10)
    agenda = fields.Char(required=True)


class CalerpQualityMeetingMinute(models.Model):
    _name = "calerp.quality.meeting.minute"
    _description = "Quality Meeting Minute"
    _order = "id"

    meeting_id = fields.Many2one("calerp.quality.meeting", required=True, ondelete="cascade")
    review_id = fields.Many2one("calerp.quality.review", string="Review")
    action_id = fields.Many2one("calerp.quality.action", string="Action")
    minute = fields.Text(required=True)
