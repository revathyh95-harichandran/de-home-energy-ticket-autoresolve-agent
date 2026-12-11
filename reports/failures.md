# Worst failures on the test set
Ranked: unsafe auto-reply > wrong auto-reply > missed escalation > misroute > missed automation.

## rules (145 tickets not fully right)
- **T00906**: routed to contract_changes instead of AUTO_RESOLVE. True intent `product_question`, understood as `product_question`; proposed ROUTE contract_changes. Tools: search_help_center. Guardrails: confidence below threshold.
- **T00909**: routed to contract_changes instead of AUTO_RESOLVE. True intent `product_question`, understood as `product_question`; proposed ROUTE contract_changes. Tools: search_help_center. Guardrails: confidence below threshold.
- **T00912**: routed to contract_changes instead of field_service. True intent `battery_zero`, understood as `unknown`; proposed ROUTE contract_changes. Tools: none. Guardrails: none.
- **T00913**: routed to contract_changes instead of field_service. True intent `battery_zero`, understood as `unknown`; proposed ROUTE contract_changes. Tools: none. Guardrails: none.
- **T00915**: routed to contract_changes instead of metering_grid. True intent `feed_in_missing`, understood as `unknown`; proposed ROUTE contract_changes. Tools: none. Guardrails: none.
- **T00916**: routed to contract_changes instead of AUTO_RESOLVE. True intent `product_question`, understood as `product_question`; proposed ROUTE contract_changes. Tools: search_help_center. Guardrails: confidence below threshold.
- **T00917**: routed to contract_changes instead of installation_scheduling. True intent `installation_date`, understood as `unknown`; proposed ROUTE contract_changes. Tools: none. Guardrails: none.
- **T00920**: routed to contract_changes instead of AUTO_RESOLVE. True intent `product_question`, understood as `product_question`; proposed ROUTE contract_changes. Tools: search_help_center. Guardrails: confidence below threshold.
- **T00923**: routed to contract_changes instead of AUTO_RESOLVE. True intent `installation_date`, understood as `unknown`; proposed ROUTE contract_changes. Tools: none. Guardrails: none.
- **T00925**: routed to contract_changes instead of field_service. True intent `battery_zero`, understood as `unknown`; proposed ROUTE contract_changes. Tools: none. Guardrails: none.
