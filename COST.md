# COST.md — AI381 Lab 6

All figures below are planning estimates, not invoices. Azure prices vary by
region, subscription, date, free grant and actual active time. Re-check the
Azure Pricing Calculator before submitting the report.

## Lab 3 and 4: Azure Container Apps (consumption plan, scale to zero)

| Item | Usage in a teaching week | Cost estimate |
|---|---|---:|
| Churn API, 0.5 vCPU / 1 GiB, about 5 active hours/week | About 9,000 vCPU-seconds and 18,000 GiB-seconds | Within the commonly published monthly free grant, if eligible |
| Log Analytics, 30-day retention | Under 0.5 GB/month | About $1 |
| Storage account for Terraform state | A few KB | Under $0.10 |

## Lab 5: AKS comparison (estimate only)

| Item | Choice | Approximate monthly cost |
|---|---|---:|
| Control plane | AKS Free tier | $0 |
| Nodes | 2 × Standard_B2s, always on, 730 h | $60–70 |
| Managed disks | 2 × 32 GB Standard SSD | About $5 |
| Load balancer + public IP | Standard | About $20 |
| Monitoring | Small managed Prometheus/Grafana footprint | $10–20 |
| **Total** | | **About $95–115/month** |

## Lab 6: vLLM CPU — Qwen3-0.6B

The required serving path in the current Lab 6 PDF is vLLM on CPU. Record
measured values from `llm/benchmark.py`; do not fill measured cells with guesses.

| Environment | Concurrency | TTFT median (s) | TTFT worst (s) | Aggregate tokens/s | Cost/hour (USD) | Cost/1M output tokens (USD) |
|---|---:|---:|---:|---:|---:|---:|
| Laptop / WSL, vLLM CPU | 1 | pending | pending | pending | electricity estimate | pending |
| Laptop / WSL, vLLM CPU | 4 | pending | pending | pending | electricity estimate | pending |
| Azure Container Apps, 2 vCPU / 4 GiB | 1 | pending | pending | pending | verify region pricing | pending |
| Azure Container Apps, 2 vCPU / 4 GiB | 4 | pending | pending | pending | verify region pricing | pending |

### Calculation

For an hourly running cost (C_h) and measured aggregate output throughput
(T) tokens/second:

[
\text{Cost per 1M output tokens}
= \frac{C_h}{T \times 3600} \times 1{,}000{,}000
]

Use output tokens/second from the benchmark and the actual hourly price for
the selected Azure region and workload. Scale-to-zero reduces idle compute
charges, but a cold start can increase first-request latency.

### Deployment feasibility note

The target specified in the lab brief is 2 vCPU / 4 GiB. The vLLM CPU image
and model can be memory-intensive; local container startup is not proof that
the same image fits the Azure target. Record whether the Azure revision starts,
its actual resource configuration, cold-start behavior, and benchmark output.
If it fails, preserve the workflow logs and explain the constraint rather than
reporting a successful deployment.

## Evidence to add before submission

- Laptop benchmark output for concurrency 1 and 4.
- Azure workflow run and public endpoint check, if deployment succeeds.
- Cloud benchmark output and the price source/date/region used.
- Final calculated cost per million output tokens.
