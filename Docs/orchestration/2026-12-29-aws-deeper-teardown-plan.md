# AWS staging: deeper teardown (done) and rebuild plan

Account 811364789032, region ap-south-1. Teardown run on **29 Dec 2026**. This file is all you need to
rebuild.

## 1. Cost

| State | Per month (gross, before credits) |
|---|---|
| Running as before 17 Dec | about $92 |
| OFF (17 to 29 Dec) | about $37, or $68 while RDS was force-restarted |
| Torn down (now) | about $8 to $9, estimated; check the bill from 1 Jan |

## 2. What was removed (17 resources)

Load balancer and 2 listeners, NAT instance, its Elastic IP and private route, bastion, ECS service,
DNS record `staging-api.unifolio.in`, 7 night schedules and their IAM policy.

## 3. What was kept

| Kept | Note |
|---|---|
| RDS `staging-rds` and data | stopped, encrypted, private, **deletion protection on** |
| Snapshot `staging-pre-teardown-2026-12-29` | manual, never expires by itself |
| PAN keys | Secrets Manager `unifolio-staging-pan-keys`. **Never delete this secret or the KMS key** |
| RDS master password | Secrets Manager, managed by RDS |
| ECR images | newest is 14 Oct 2026 |
| VPC, ECS cluster, task definitions, S3, ACM certificates, 12 job schedules (disabled) | |
| Route 53, SES, `docs.unifolio.in`, marketing site | LeapSwitch staging depends on Route 53 and SES |
| Windows server `i-088fe65de2009b061` | stopped. Its remote-desktop rule is open to anyone: close it before starting |

Added while parked (`infra/envs/staging/keep-rds-stopped.tf`): a 21:05 IST nightly database stop, and an
email when AWS force-starts it. The rebuild removes both by itself.

## 4. Rebuild

### You need
- This repository (a fresh clone of `leapswitch-redesign` is enough).
- WSL or Linux with `aws`, `terraform`, `jq`, `curl`, and AWS credentials for the account.

Nothing else. PAN keys come from Secrets Manager. `terraform.tfvars` is not in git, so the script
supplies those three email settings itself. Terraform state is in S3
(`unifolio-tfstate-staging-811364789032`, lock table `unifolio-tfstate-lock-staging`).

### Steps
1. `./scripts/aws-rebuild.sh plan` changes nothing. On 29 Dec it gave **18 to add, 13 to change,
   4 to destroy**.
2. Check the plan:
   - The 4 destroys are only the `keep_rds_stopped` resources.
   - The database, KMS key and `secret_version.pan_keys` are **not** replaced or destroyed.
3. `./scripts/aws-rebuild.sh apply` starts the database, plans again, asks for `yes`, applies, and
   checks `https://staging-api.unifolio.in/health`. Estimate 15 to 25 minutes. Never rehearsed.
4. Sign in on the AWS app and confirm an email code arrives.
5. In the Claude app, disable the scheduled task `aws-rds-stopped-check`.

### What the apply changes besides recreating things
- All 19 schedules are enabled: data jobs run again and the stack stops at 21:00 and starts 04:45 IST.
- ECS goes to 1 task.
- New NAT and bastion servers, with new IDs and a new outbound IP. Give the new IP to any vendor that
  allow-lists it (none does today).
- The database gets a minor version update in its maintenance window.
- A second alert address is subscribed and gets a confirmation email.

### If it fails
| Symptom | Do |
|---|---|
| Apply stops half way | Run `apply` again. Terraform continues from what exists |
| "database is not available" | Wait until the console shows `available`, run again |
| State lock error | Make sure no other run is active, then `terraform force-unlock <id>` |
| NAT image not found | The `fck-nat` publisher changed it. Update the filter in `modules/networking/main.tf` |
| Health check fails | Read CloudWatch log group `/ecs/staging-backend` |
| Database lost or damaged | Restore the snapshot in section 3, then import it into Terraform before applying |

### After it is up
`scripts/staging-state.sh {status|off|minimal|bump}` works again; it now finds the servers by name.

## 5. Pre-production and production
This rebuild gives back **staging only**, running October's code. Going further needs:
- A new image built from the current branch, pushed to ECR, and database migrations.
- A separate Terraform environment folder for pre-production and another for production, each with its
  own network, database, keys and domain. Neither exists yet.
- If LeapSwitch data moves to AWS, AWS must use the **LeapSwitch** PAN key and pepper (VM `.env`), or
  those PANs cannot be read. Whether they match the AWS ones has not been checked.

## 6. Never
- A plain `terraform destroy` in `infra/envs/staging`: it removes the docs site and tries to remove data.
- Applying with made-up or empty PAN keys: it overwrites the stored ones.
