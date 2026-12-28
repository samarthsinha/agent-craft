# Infrastructure as code

Checked December 2026: Terraform 1.17 and OpenTofu 1.13, AWS provider 6. The two tools have diverged, so check a feature exists in the one the project uses.

## Contents
- Layout and state
- Deploy role with OIDC
- Applying safely
- Refactoring and importing
- Modules
- Drift

## Layout and state

```
infra/
  modules/service/        reusable, no provider or backend blocks
  live/staging/network/   one state each
  live/staging/orders/
  live/production/network/
  live/production/orders/
```

Split state by environment and by how often things change, so that a mistake in one service can't delete the network. Use separate directories and accounts for environments; workspaces are easy to mix up.

State can contain secrets in plain text. Encrypt it, version it, restrict who reads it, and never commit it.

```hcl
terraform {
  required_version = "~> 1.17"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
  backend "s3" {
    bucket       = "acme-tfstate-production"
    key          = "orders/terraform.tfstate"
    region       = "eu-west-1"
    encrypt      = true
    use_lockfile = true
  }
}
```

`use_lockfile` replaces the DynamoDB lock table, which is deprecated. It is off by default. To migrate, set both for one release, then remove the table. Commit `.terraform.lock.hcl`.

## Deploy role with OIDC

```hcl
variable "github_subject" {
  description = "Exact OIDC subject, for example repo:acme@123456/orders@456789:environment:production"
  type        = string

  validation {
    condition     = startswith(var.github_subject, "repo:") && !strcontains(var.github_subject, "*")
    error_message = "Use one exact subject without wildcards."
  }
}

data "aws_iam_openid_connect_provider" "github" {
  url = "https://token.actions.githubusercontent.com"
}

data "aws_iam_policy_document" "deploy_trust" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [data.aws_iam_openid_connect_provider.github.arn]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values   = [var.github_subject]
    }
  }
}

resource "aws_iam_role" "deploy" {
  name                 = "orders-deploy"
  assume_role_policy   = data.aws_iam_policy_document.deploy_trust.json
  max_session_duration = 3600
}
```

The two subject formats are explained in [ci-cd.md](ci-cd.md). Give pull request plans a separate role. Read-only isn't harmless: a plan runs provider code from the pull request and can read state, so don't run it for untrusted forks.

## Applying safely

```bash
terraform plan -out=tfplan
terraform show -no-color tfplan
terraform apply tfplan
```

- Apply the saved plan. A fresh `apply` may do something nobody reviewed. The plan file can hold secrets, so keep it briefly and privately.
- Look for `-/+` (replace) and `-` (destroy). On a database, bucket or key this means data loss.
- Protect stateful resources twice: `prevent_destroy` in code and deletion protection in the cloud. Removing the whole resource block also removes `prevent_destroy`.
- `-target` is for emergencies. `-auto-approve` belongs only in a pipeline that applies a reviewed plan.
- If an apply fails halfway, read the state and plan again. Don't delete a lock without confirming that nobody is running.

## Refactoring and importing

Renaming a resource makes the tool destroy and create it, unless you say it moved:

```hcl
moved {
  from = aws_s3_bucket.data
  to   = aws_s3_bucket.invoices
}
```

Use `import` blocks for existing resources and `removed` blocks to stop managing one without deleting it. Both can be reviewed, unlike state commands. The plan should then show no changes.

Prefer `for_each` with stable keys over `count`: deleting the first item of a counted list shifts, and may replace, all the others.

## Modules

Write one when a second real use exists. Give it few inputs with types and validation, safe defaults and useful outputs. Pin module versions. A module that only wraps one resource and passes every argument through adds nothing.

Check in CI: `fmt -check`, `validate`, a linter such as tflint, a security scanner, and `terraform test` for modules with logic. Tag resources with owner, service and environment.

## Drift

Run a scheduled `plan -detailed-exitcode`: 0 is clean, 2 means a difference. For each difference decide whether to bring it into code or revert it. Ignore a field with `ignore_changes` only when another system really owns it, such as an autoscaler's replica count.
