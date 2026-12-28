# AI Ops Copilot - Requirements & Scope

## Target Business Questions
- Net/gross sales, order count, and average order value over a selected period
- Top products, categories, or countries by revenue and volume
- Cancelled/returned order patterns and return rate
- Period-over-period trends and anomalies
- Scheduled summary and threshold alert when return rate exceeds configured limit

## Metric Definitions
- Gross Sales: Sum of quantity * unit_price (document how cancelled/credit rows are treated)
- Net Sales: Gross sales adjusted for eligible returns/cancellations as defined in the dataset
- Orders: Count of distinct eligible order/invoice IDs (never line-item count)
- Average Order Value (AOV): Net/gross sales divided by distinct eligible orders (safe against zero division)
- Return Rate: Returned/cancelled orders or units divided by total orders or units (explicitly labeled)

## AI Agent Boundaries (v1)
- Allowed: Call approved read-only backend tools and explain returned results with period/filter metadata
- Disallowed: No arbitrary LLM-generated SQL execution, no write/mutation actions, no PII exposure, no unverified claims
