# Capability and authorisation

Choose the smallest combination of skills, scripts and connectors visible on the current host that will finish the job. Where tools already exist, weigh fit, reliability, time, data flow and maintenance cost. For a simple task, one sentence explains the choice; only list a comparison table when several candidates would change the delivery.

| Situation | What to do |
| --- | --- |
| Already allowed to create or fix files in a named directory | Work inside it and verify; leave other users' or projects' files alone. |
| A new outbound send, publication, payment, access to sensitive data, or a broad overwrite | Name the recipient, the data and the effect, and obtain the matching authorisation. |
| The user skips a tool | Record "not used in this round", pick the alternative, and keep the tool authorisation and the skip separate. |
| The user wants the same authorisation next time | Record it only where the host supports it, the scope is explicit and it can be revoked. Keep the permission in the user's settings, never in the skill you distribute. |
| A sub-step fails | Keep the error and the finished artefacts, carry on with the independent parts, and do not resubmit an outbound action. |

L0 is read-only, L1 is decided case by case, L2 is a permission scoped to this session, and L3 is a persistent permission the host manages. An existing permission covers only the same data, purpose and target; a new outbound action is checked separately before it runs.
