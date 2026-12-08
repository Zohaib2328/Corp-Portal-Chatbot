# Admin guide: updating the Helpbot without code changes

| To change | Edit | Notes |
|---|---|---|
| Who gets which complaints | `teams.csv`, `routing_rules.csv` | `default_team` must exist in teams.csv; fallback category `general_question` is required |
| What counts as a serious concern | `severity_rules.csv` | phrases separated by `|`, English and Urdu columns; rules can only raise severity |
| Self-service answers | `issue_catalog.csv`, `error_codes.csv`, `faq/`, `policies/` | documents need front-matter: doc_id, title, team, audience, language, version |
| Fees, limits, cut-offs | `limits_fees.csv` | the bot quotes these verbatim with effective dates; if absent it says it cannot confirm |
| Alert channel | `teams.csv` email / webhook_url; `config.yaml` notifications.mode = live | SMTP via env SMTP_HOST/PORT/USER/PASSWORD/FROM |
| Thresholds and limits | `config.yaml` | handoff, stakes bands, rate limits, grounding floor |

After editing: admin app > Data health > **Reload**. Read the report: errors mean the edit was rejected and the old pack is still live. Roll back from the same page.
Review **Knowledge gaps** weekly: add an FAQ/issue/error-code for the most frequent unanswered questions.

**Escalation mode** (`config.yaml`): `on_request` (default) creates a case only when the client asks (yes / talk to a person / raise a ticket). `auto` also opens serious-concern cases immediately. The client's email comes from the signed portal token (`email` claim) and receives a copy of each ticket.
