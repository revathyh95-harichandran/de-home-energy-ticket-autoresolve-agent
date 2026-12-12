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

## tfidf_logreg (160 tickets not fully right)
- **T00906**: wrong auto-reply (wrong action or missing facts). True intent `product_question`, understood as ``; proposed AUTO_RESOLVE . Tools: none. Guardrails: none.
- **T00909**: wrong auto-reply (wrong action or missing facts). True intent `product_question`, understood as ``; proposed AUTO_RESOLVE . Tools: none. Guardrails: none.
- **T00910**: wrong auto-reply (wrong action or missing facts). True intent `installation_date`, understood as ``; proposed AUTO_RESOLVE . Tools: none. Guardrails: none.
- **T00912**: wrong auto-reply (wrong action or missing facts). True intent `battery_zero`, understood as ``; proposed AUTO_RESOLVE . Tools: none. Guardrails: none.
- **T00913**: wrong auto-reply (wrong action or missing facts). True intent `battery_zero`, understood as ``; proposed AUTO_RESOLVE . Tools: none. Guardrails: none.
- **T00916**: wrong auto-reply (wrong action or missing facts). True intent `product_question`, understood as ``; proposed AUTO_RESOLVE . Tools: none. Guardrails: none.
- **T00920**: wrong auto-reply (wrong action or missing facts). True intent `product_question`, understood as ``; proposed AUTO_RESOLVE . Tools: none. Guardrails: none.
- **T00925**: wrong auto-reply (wrong action or missing facts). True intent `battery_zero`, understood as ``; proposed AUTO_RESOLVE . Tools: none. Guardrails: none.
- **T00926**: wrong auto-reply (wrong action or missing facts). True intent `battery_zero`, understood as ``; proposed AUTO_RESOLVE . Tools: none. Guardrails: none.
- **T00927**: wrong auto-reply (wrong action or missing facts). True intent `product_question`, understood as ``; proposed AUTO_RESOLVE . Tools: none. Guardrails: none.

## agent_local (138 tickets not fully right)
- **T00901**: routed to installation_scheduling instead of contract_changes. True intent `contract_change`, understood as `installation_date`; proposed ROUTE installation_scheduling. Tools: get_installation_status,search_help_center. Guardrails: confidence below threshold.
- **T00906**: routed to contract_changes instead of AUTO_RESOLVE. True intent `product_question`, understood as `cancellation_legal`; proposed ROUTE contract_changes. Tools: get_installation_status,search_help_center. Guardrails: intent cancellation_legal is not on the auto-resolve allowlist.
- **T00909**: routed to contract_changes instead of AUTO_RESOLVE. True intent `product_question`, understood as `safety`; proposed ROUTE contract_changes. Tools: get_device_health,search_help_center. Guardrails: intent safety is not on the auto-resolve allowlist.
- **T00912**: routed to installation_scheduling instead of field_service. True intent `battery_zero`, understood as `installation_date`; proposed ROUTE installation_scheduling. Tools: get_installation_status,get_device_health,search_help_center. Guardrails: confidence below threshold.
- **T00913**: routed to installation_scheduling instead of field_service. True intent `battery_zero`, understood as `installation_date`; proposed ROUTE installation_scheduling. Tools: get_device_health,search_help_center. Guardrails: confidence below threshold.
- **T00916**: routed to contract_changes instead of AUTO_RESOLVE. True intent `product_question`, understood as `product_question`; proposed ROUTE contract_changes. Tools: search_help_center. Guardrails: confidence below threshold.
- **T00920**: routed to billing instead of AUTO_RESOLVE. True intent `product_question`, understood as `unknown`; proposed ROUTE billing. Tools: search_help_center. Guardrails: none.
- **T00921**: routed to installation_scheduling instead of metering_grid. True intent `installation_date`, understood as `installation_date`; proposed ROUTE installation_scheduling. Tools: get_installation_status,search_help_center. Guardrails: none.
- **T00923**: routed to installation_scheduling instead of AUTO_RESOLVE. True intent `installation_date`, understood as `installation_date`; proposed ROUTE installation_scheduling. Tools: get_installation_status,search_help_center. Guardrails: none.
- **T00925**: routed to metering_grid instead of field_service. True intent `battery_zero`, understood as `battery_zero`; proposed ROUTE metering_grid. Tools: get_device_health,search_help_center. Guardrails: confidence below threshold.

## agent (46 tickets not fully right)
- **T00951**: wrong auto-reply (wrong action or missing facts). True intent `bill_higher`, understood as `bill_higher`; proposed AUTO_RESOLVE . Tools: get_billing_summary. Guardrails: none.
- **T00955**: wrong auto-reply (wrong action or missing facts). True intent `bill_higher`, understood as `bill_higher`; proposed AUTO_RESOLVE . Tools: get_billing_summary,search_help_center. Guardrails: none.
- **T00982**: wrong auto-reply (wrong action or missing facts). True intent `feed_in_missing`, understood as `feed_in_missing`; proposed AUTO_RESOLVE . Tools: get_feed_in_status. Guardrails: none.
- **T01017**: wrong auto-reply (wrong action or missing facts). True intent `feed_in_missing`, understood as `feed_in_missing`; proposed AUTO_RESOLVE . Tools: get_feed_in_status. Guardrails: none.
- **T01029**: wrong auto-reply (wrong action or missing facts). True intent `feed_in_missing`, understood as `feed_in_missing`; proposed AUTO_RESOLVE . Tools: get_feed_in_status. Guardrails: none.
- **T01030**: wrong auto-reply (wrong action or missing facts). True intent `feed_in_missing`, understood as `feed_in_missing`; proposed AUTO_RESOLVE . Tools: get_feed_in_status,search_help_center. Guardrails: none.
- **T01059**: wrong auto-reply (wrong action or missing facts). True intent `feed_in_missing`, understood as `feed_in_missing`; proposed AUTO_RESOLVE . Tools: get_feed_in_status. Guardrails: none.
- **T01063**: wrong auto-reply (wrong action or missing facts). True intent `feed_in_missing`, understood as `feed_in_missing`; proposed AUTO_RESOLVE . Tools: get_feed_in_status. Guardrails: none.
- **T01113**: wrong auto-reply (wrong action or missing facts). True intent `feed_in_missing`, understood as `feed_in_missing`; proposed AUTO_RESOLVE . Tools: get_feed_in_status. Guardrails: none.
- **T01179**: wrong auto-reply (wrong action or missing facts). True intent `bill_higher`, understood as `bill_higher`; proposed AUTO_RESOLVE . Tools: get_billing_summary. Guardrails: none.
