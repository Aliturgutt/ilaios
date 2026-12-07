# RELEASE.R01 AWS Canary

This OpenTofu-compatible package is bounded to AWS account `101180464425`,
`eu-central-1`, and `canary.ilaios.com`. `enable_canary` defaults to `false`.
No apply is permitted while `external_spend: false` remains authoritative.

The minimum runtime is one immutable-digest ECS Fargate task behind an
allowlisted TLS ALB, encrypted EFS for the proven SQLite/filesystem adapters,
ECR, CloudWatch, scoped task identities, ACM, and a referenced Secrets Manager
secret. EKS, RDS, S3, SQS, NAT Gateway, Route 53, and a second region are not
introduced. The task has no public ingress; its public IP avoids chargeable NAT
or VPC endpoints for bounded Canary egress.

Promotion requires `enable_canary=true`, an approved non-empty CIDR allowlist,
an immutable image digest, a validated ACM certificate ARN, an approved secret
ARN, `REQUIRED_EXTERNAL_SPEND_APPROVAL`, and `EXPLICIT_HUMAN_RELEASE_PROMOTION`.
Cloudflare DNS remains separate: create only a DNS-only CNAME for
`canary.ilaios.com` to the ALB target. Roll back to the prior immutable ECS task
definition; the ECS deployment circuit breaker also rolls back failed rollout.

## Existing runtime maintenance pause

For an explicitly authorized pause of an existing R03 deployment, select
`maintenance.tfvars` with `-var-file=maintenance.tfvars`. The same existing
ECS service is retained at desired count zero. The ALB and HTTPS listener are
absent; the target group, encrypted EFS, access point, mount targets, network,
task definitions, registry, logs and scoped identities remain configured.
Existing active-release defaults and approval requirements are unchanged.
The pause profile is not auto-loaded and is not a deployment authorization.
Release-stage tags retain lineage; use the maintenance output and live task
and load balancer counts to determine availability.

Do not use `enable_canary=false` to pause an existing stateful deployment.
Before any apply, recover the exact authoritative serialized state and supply
the existing approved immutable image, CIDR, certificate, secret references,
and other deployed settings. If the state is missing or drift makes the plan
unbounded, stop and obtain a governed state recovery/reconciliation review.
Reject a pause plan that deletes/replaces persistent resources, changes the
task definition or creates/resumes compute. Record the plan and approval.
Do not reconstruct state blindly or apply from a new empty state.
A live operator pause already performed outside IaC is not reconciled merely
by committing this profile. Resume requires fresh approval, the exact
reconciled state, an approved active-release plan and a new DNS target if
the ALB was removed; do not reuse the former ALB hostname.
