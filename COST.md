# COST.md — AI381 Lab 6

## Scope and evidence status

This branch is being completed without an Azure account. Therefore, it has **no Azure deployment, public cloud endpoint, cloud benchmark, or verified Azure price**. Do not report Azure cost figures or claim that the cloud portion was completed.

All measured performance and cost fields below remain pending until collected from the actual local vLLM run. Do not replace pending values with estimates.

## Lab 6 — vLLM CPU / Qwen3-0.6B

| Environment | Concurrency | TTFT median (s) | TTFT worst (s) | Aggregate output tokens/s | Cost/hour | Cost/1M output tokens |
|---|---:|---:|---:|---:|---:|---:|
| Laptop / WSL, vLLM CPU | 1 | pending | pending | pending | not measured | pending |
| Laptop / WSL, vLLM CPU | 4 | pending | pending | pending | not measured | pending |
| Local container limited to 2 vCPU / 4 GiB | 1 | pending | pending | pending | not measured | pending |
| Local container limited to 2 vCPU / 4 GiB | 4 | pending | pending | pending | not measured | pending |

The resource-limited local container is a local experiment only. It is **not** equivalent to Azure Container Apps and does not establish cloud startup feasibility, cold-start latency, or cloud pricing.

### Calculation

If a real hourly operating cost (C_h) is known and measured aggregate throughput is (T) output tokens/second:

\[
\text{Cost per 1M output tokens}
= \frac{C_h}{T \times 3600} \times 1{,}000{,}000
\]

For a laptop, a defensible electricity estimate would require measured average power draw in kW and the applicable electricity tariff:

\[
C_h = \text{average power (kW)} \times \text{tariff (currency/kWh)}
\]

No power draw or tariff has been measured for this run, so laptop cost remains unreported.

## Other lab infrastructure

Costs for the existing Lab 3/5 infrastructure are outside the Lab 6 local-only measurement. Do not treat historical estimates for Azure, AKS, storage, logging, or monitoring as actual spend. If those resources were provisioned, use the provider's billing data for the relevant dates and region.

## Evidence to add before submission

- Actual laptop benchmark output at concurrency 1 and 4.
- Actual local constrained-container benchmark output, if it runs successfully.
- The hardware/resource limits and software/model versions used for each run.
- A measured power draw and tariff only if reporting local electricity cost.
- If Azure is later enabled: deployment run, public endpoint check, cloud benchmark, region, price source/date, and actual hourly price.

## Submission limitation

The official Lab 6 brief asks for Azure Container Apps deployment, a public endpoint, and a cloud benchmark. Those deliverables are not completed in this local-only branch. Ask the instructor whether the substitute is acceptable.
