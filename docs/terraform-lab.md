# Terraform "final build" — Lab design (not built yet)

The question: after the user finishes the learning path, what do they build — and
do we run a real `terraform` CLI in the background, or show a canvas?

**Recommendation: both, in one Lab screen, with a strict safety split.**

- **Canvas** (always available): the target AWS foundation rendered as a diagram
  (VPC → subnet → security group → EC2, plus S3). Clicking a node highlights the
  matching HCL block.
- **CLI runner** (sandboxed): runs only read-only commands in a temp directory —
  `init -backend=false`, `validate`, `fmt -check`, and a *simulated* `plan`.
- **`apply`** is never run against real AWS in the demo. Optional stretch:
  LocalStack in Docker, where `apply` creates local mock resources and is safe.

## Why not run real `apply`

| Risk | Consequence |
|---|---|
| AWS credentials needed | Violates "never keep a secret" if handled carelessly; costs money |
| Real resources created | Unpredictable demo, cleanup risk |
| Provider download | Slow/offline demo failure |
| Security review | Shell execution is the highest-risk surface in the app |

`terraform init` and `terraform validate` are safe and impressive on screen.
For the "create" moment, use LocalStack or a deterministic simulated plan.

## Lab flow

1. Path complete → "Build it" opens the Lab.
2. App scaffolds a small project from a template:

   ```text
   lab/
     main.tf          # provider, VPC, subnet, SG, EC2, S3
     variables.tf     # region, CIDR, instance type
     outputs.tf       # vpc_id, instance_ip, bucket_name
     terraform.tfvars
   ```

3. Canvas shows the same graph the HCL declares.
4. User runs `init` → `validate` → `plan`; output streams into the terminal panel.
5. Simulated plan shows `+3 to add, ~1 to change` with a per-resource diff.
6. "Apply (sandbox)" only enabled when LocalStack mode is on.

## Backend design

| Endpoint | Purpose |
|---|---|
| `POST /api/lab` | Create a lab from a template; returns id, files, graph |
| `GET /api/lab/{id}` | Files, graph, last command outputs |
| `POST /api/lab/{id}/run` | Run an allowlisted command; returns stdout/stderr/exit code |
| `POST /api/lab/{id}/reset` | Recreate the temp directory |

Runner rules:

- Allowlist exactly: `terraform init -backend=false`, `terraform validate`,
  `terraform fmt -check`, `terraform plan -refresh=false` (simulated mode).
- `subprocess.run([...], shell=False, cwd=tempdir, timeout=10, env=minimal_env)`.
- Strip `AWS_*` variables from the child environment.
- Per-lab temp directory under the OS temp dir; delete on reset.
- Cap output to 64 KB; return exit code and truncated log.
- No user-supplied command strings, ever.

## Canvas data

Keep the graph declarative and small:

```json
{
  "nodes": [
    {"id": "vpc", "type": "aws_vpc", "label": "VPC"},
    {"id": "subnet", "type": "aws_subnet", "label": "Public subnet"},
    {"id": "sg", "type": "aws_security_group", "label": "Security group"},
    {"id": "ec2", "type": "aws_instance", "label": "EC2"},
    {"id": "s3", "type": "aws_s3_bucket", "label": "S3"}
  ],
  "edges": [
    {"from": "vpc", "to": "subnet"},
    {"from": "subnet", "to": "ec2"},
    {"from": "sg", "to": "ec2"},
    {"from": "ec2", "to": "s3"}
  ]
}
```

The frontend renders SVG nodes; no diagram library needed for five nodes.

## Demo script (≈30 seconds of the video)

1. Path complete → open Lab.
2. Canvas highlights the VPC; click → matching HCL scrolls into view.
3. Run `init` → `validate` → `plan`; show real CLI output.
4. Plan diff: `+3 to add`.
5. Say: "apply runs against LocalStack, never a real account."
6. If LocalStack is unavailable: show the simulated plan and the disabled
   "Apply" button with an explanation.

## Build order

1. Template + file tree + canvas (no execution) — highest demo value, zero risk.
2. `init`/`validate` runner with allowlist and timeout.
3. Simulated plan diff from a fixture.
4. LocalStack mode (stretch).

## Decision log seed

### D5. Lab runs read-only Terraform commands, never real `apply`

- **When:** day 1
- **Area:** safety / architecture
- **Context:** a "final build" is compelling, but real AWS applies need secrets, cost money and can fail live.
- **Options considered:** real AWS apply; LocalStack apply; read-only CLI + simulated plan + canvas.
- **Choice:** canvas + allowlisted `init`/`validate`/`fmt` + simulated plan; LocalStack as an opt-in stretch.
- **Why:** demonstrates real Terraform output without credential or cost risk. Trade-off: no real resources in the default demo.
- **Agent's role:** proposed the allowlist and the simulated plan; I rejected any `shell=True` path.
- **Commits:** _fill in_
- **Looking back:** _fill in_
