#!/usr/bin/env bash
# Rebuilds the parked AWS staging stack. Run in WSL from anywhere in the repo.
#   ./scripts/aws-rebuild.sh plan    shows what would change, changes nothing
#   ./scripts/aws-rebuild.sh apply   starts the database, plans, asks, applies, health-checks
# PAN keys are read from AWS Secrets Manager; nothing is typed or printed.
# Background: Docs/orchestration/2026-12-29-aws-deeper-teardown-plan.md
set -euo pipefail

MODE="${1:-}"
[[ "$MODE" == plan || "$MODE" == apply ]] || { echo "Usage: $0 {plan|apply}" >&2; exit 1; }
export AWS_REGION=ap-south-1 AWS_PAGER=""
TF_DIR="$(cd "$(dirname "$0")/.." && pwd)/infra/envs/staging"

for c in aws terraform jq curl; do command -v "$c" >/dev/null || { echo "Missing tool: $c" >&2; exit 1; }; done
account=$(aws sts get-caller-identity --query Account --output text)
[[ "$account" == 811364789032 ]] || { echo "Wrong AWS account: $account" >&2; exit 1; }

# A wrong or empty value here would overwrite the stored keys and make saved PANs unreadable.
secret=$(aws secretsmanager get-secret-value --secret-id unifolio-staging-pan-keys --query SecretString --output text)
TF_VAR_pan_encryption_key=$(jq -er .PAN_ENCRYPTION_KEY <<<"$secret")
TF_VAR_pan_lookup_pepper=$(jq -er .PAN_LOOKUP_PEPPER <<<"$secret")
export TF_VAR_pan_encryption_key TF_VAR_pan_lookup_pepper

# terraform.tfvars is gitignored, so a fresh clone lacks it and email would silently fall back
# to stub mode. These are the live values (not secrets); a local tfvars file still overrides them.
export TF_VAR_email_delivery_mode=ses
export TF_VAR_ses_from_email=no-reply@unifolio.in
export TF_VAR_ses_identity_arn=arn:aws:ses:ap-south-1:811364789032:identity/unifolio.in

terraform -chdir="$TF_DIR" init -input=false >/dev/null

if [[ "$MODE" == plan ]]; then
  terraform -chdir="$TF_DIR" plan -input=false -lock=false
  exit 0
fi

# Terraform cannot modify a stopped database.
status=$(aws rds describe-db-instances --db-instance-identifier staging-rds --query 'DBInstances[0].DBInstanceStatus' --output text)
if [[ "$status" == stopped ]]; then
  echo "Starting the database (about 10 minutes)..."
  aws rds start-db-instance --db-instance-identifier staging-rds >/dev/null
fi
aws rds wait db-instance-available --db-instance-identifier staging-rds

terraform -chdir="$TF_DIR" plan -input=false -out=rebuild.tfplan
echo
echo "Read the plan above. STOP if it replaces or destroys the database, the KMS key,"
echo "or aws_secretsmanager_secret_version.pan_keys."
read -rp "Type yes to apply: " answer
[[ "$answer" == yes ]] || { echo "Not applied."; rm -f "$TF_DIR/rebuild.tfplan"; exit 1; }
terraform -chdir="$TF_DIR" apply -input=false rebuild.tfplan
rm -f "$TF_DIR/rebuild.tfplan"

aws ecs wait services-stable --cluster unifolio-staging --services unifolio-staging-backend
curl -fsS -m 30 https://staging-api.unifolio.in/health && echo && echo "Rebuild done."
