# DevOps project roadmap

These six projects are planned. Start with Linux and Git practice, then carry one small Node.js service through containerization, CI, and AWS deployment. Each milestone defines what to finish before publishing the repository.

## 1. `devops-learning-lab`

Practice diagnosing a local service with Git history, Linux permissions, logs, and HTTP checks. Write short labs with setup commands, an observable failure, and a recovery procedure. Start with a bad port and a missing environment variable.

**First release** · A fresh Linux shell can follow three labs end to end. Each lab shows the diagnostic command, the fix, and a successful health check.

## 2. `dockerized-web-app`

Build a small Node.js service with a test suite and a `/healthz` endpoint. Add a lockfile-based Docker build, a non-root runtime user, a `.dockerignore` file, and Docker Compose for local verification.

**First release** · A clean clone starts with `docker compose up --build`. The README gives the test command, the expected health response, and the steps to stop the service.

## 3. `ci-cd-pipeline`

Write a reusable GitHub Actions workflow and wire it into the containerized app. Lint, test, and build on pull requests. Publish the image to GitHub Container Registry on release tags, with package write permissions scoped to the publishing job.

**First release** · A failing check blocks a test pull request, a passing run shows all checks, and a tagged release publishes an image that can be pulled by digest. Link those runs in the README.

## 4. `linux-automation-scripts`

Write Bash utilities for a disk-usage report and a backup-and-restore exercise. Support a dry run for backup, accept explicit source and destination paths, and return clear exit codes.

**First release** · Example commands run against test directories. A restore exercise verifies the recovered files against the original checksums, and a dry run lists the actions it would take.

## 5. `cloud-deployment-project`

Deploy the app’s published image to a small AWS EC2 instance. Use an instance role and AWS Systems Manager for administration. Record the image digest, runtime logs, health-check procedure, estimated cost, and commands to roll back or tear down the deployment.

**First release** · The runbook documents a healthy deployment, a rollback to a previous image digest, and verified cleanup of the sandbox resources.

## 6. `terraform-infrastructure`

Rebuild the deployment infrastructure with Terraform, including the network, security group, instance, and IAM role. Pin the provider and commit the dependency lockfile. Document state storage and keep state files out of version control.

**First release** · CI runs `terraform fmt -check` and `terraform validate`. The README records a sandbox plan, successful provisioning, a health check, and a clean destroy, with account-specific values removed.
