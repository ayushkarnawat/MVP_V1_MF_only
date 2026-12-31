# Parked-AWS safety net, used only while the stack is torn down
# (Docs/orchestration/2026-12-29-aws-deeper-teardown-plan.md).
# Default is false, so the rebuild (`terraform apply`) removes all of this by itself and the
# database is never switched off under a running environment.
# Literal identifiers on purpose: a targeted apply must not pull the database module in.
variable "keep_rds_stopped" {
  description = "Stop staging RDS every night and email when AWS force-starts it."
  type        = bool
  default     = false
}

data "aws_iam_policy_document" "keep_rds_stopped_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["scheduler.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "keep_rds_stopped" {
  count              = var.keep_rds_stopped ? 1 : 0
  name               = "unifolio-staging-keep-rds-stopped"
  assume_role_policy = data.aws_iam_policy_document.keep_rds_stopped_assume.json
}

resource "aws_iam_role_policy" "keep_rds_stopped" {
  count = var.keep_rds_stopped ? 1 : 0
  name  = "stop-staging-rds"
  role  = aws_iam_role.keep_rds_stopped[0].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "rds:StopDBInstance"
      Resource = "arn:aws:rds:ap-south-1:811364789032:db:staging-rds"
    }]
  })
}

# AWS restarts a stopped RDS instance after 7 days. This stops it again the same night.
# On an already stopped instance the call just fails, which is harmless.
resource "aws_scheduler_schedule" "keep_rds_stopped" {
  count                        = var.keep_rds_stopped ? 1 : 0
  name                         = "unifolio-staging-keep-rds-stopped"
  schedule_expression          = "cron(5 21 * * ? *)"
  schedule_expression_timezone = "Asia/Kolkata"

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = "arn:aws:scheduler:::aws-sdk:rds:stopDBInstance"
    role_arn = aws_iam_role.keep_rds_stopped[0].arn
    input    = jsonencode({ DbInstanceIdentifier = "staging-rds" })
  }
}

# Email when the database is force-started (RDS "notification" category). Uses the ops-alerts
# topic, whose email subscription is already confirmed.
resource "aws_db_event_subscription" "keep_rds_stopped" {
  count            = var.keep_rds_stopped ? 1 : 0
  name             = "unifolio-staging-rds-restart-reminder"
  sns_topic        = "arn:aws:sns:ap-south-1:811364789032:unifolio-staging-ops-alerts"
  source_type      = "db-instance"
  source_ids       = ["staging-rds"]
  event_categories = ["notification"]
}
