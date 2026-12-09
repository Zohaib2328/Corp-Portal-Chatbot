# Corporate Portal Helpbot

A complaint-resolution chatbot for the **Corporate Portal** (salary and bulk-payment disbursement for business clients).
It resolves common problems from your own knowledge pack, and raises a saved, routed, notified **case** for serious or unresolved ones.
Standalone project: no code, data or environment shared with any other bot.

## Principles (this product moves money)
- The model only *proposes* (category/severity). **Code decides** routing, severity floor, priority, case creation and every statement about money.
- The bot never approves, retries, reverses, freezes or recalls a payment, and says so when asked, whoever asks.
- PINs/OTPs/passwords/tokens are masked before any model call and never stored. Identifiers (CNIC, phone, account) are masked in logs and prompts.
- Every lookup and case read is scoped to the client from the signed portal token (tenant isolation tested).
- **A person is involved only when the client asks** (`escalation: on_request` in `config.yaml`, the default). Serious concerns (fraud, wrong beneficiary, compromised access, breach) get an urgent message with the hotline and a one-tap "Yes, raise it now"; nothing is sent to any team until the client says yes, taps the button, or asks for a person/ticket. Set `escalation: auto` to open serious cases immediately instead.
- When a case is raised, the team gets the ticket by email/webhook and, if the portal supplied the client's email, the client gets a copy.

## Run
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest tests/selftest.py -q        # offline checks
.venv/bin/python -m eval.run                           # offline evaluation (85 gold cases)
.venv/bin/streamlit run app.py                         # client chat (demo mode)
HELPBOT_ADMIN_PASSWORD=change-me .venv/bin/streamlit run admin.py
PORTAL_SIGNING_SECRET=... HELPBOT_ADMIN_TOKEN=... .venv/bin/uvicorn helpbot.api:app --port 8000
```
Optional model: put `GOOGLE_API_KEY=...` in a `.env` file (copy `.env.example`), or `export GOOGLE_API_KEY=...` (use a key created for THIS project). Without a key the bot runs on rules + retrieval only.

## Plug and play
Edit files in `knowledge_pack/` (teams, routing rules, severity rules, issues, error codes, limits/fees, FAQ and policy documents, config.yaml) and press **Reload** in the admin app (or POST `/admin/reload`). A pack that fails validation is rejected with a report and the previous pack keeps serving; snapshots allow rollback. See `docs/admin_guide.md`.

## Honest status
- Verified offline: 48 self-tests and 149 gold cases (20 serious-concern cases, recall 20/20; 10 Urdu; 10 injection; 10 credential-in-chat; 8 cross-tenant; 5 cut-off). The gold set is small and written by the developer, so it proves the rules, not real-world recall. Replace/extend it with real complaints before go-live.
- Not yet verified: the live Gemini path (no key was configured for this project), live SMTP/webhook delivery (dry-run only), Urdu wording by a native speaker, load behaviour.
- `batch_status.csv` is demo data behind a read-only `PortalLookup` interface; the real portal API is not connected.
- No regulatory timelines are hard-coded. `sla_hours` and `complaint_class` are placeholders for Compliance to set.

## Clients describe problems, they rarely know error codes
The bot is built for plain-language problems first (most clients) and error codes second:
- every error code and issue carries the words clients actually use (`user_symptoms`), and `synonyms.csv` maps everyday wording ("wages", "sitting there", "log in") to the pack's wording
- if two fixes fit, it asks "which sounds closest?" with tap-able choices instead of guessing; if the message is too vague it asks what is going wrong; a batch ID alone shows status and asks what is wrong
- codes and batch IDs are optional; typing a code answers directly
- result on 40 held-out plain-language messages: 38 answered directly or guided to the right choice; the other 2 asked a clarifying question or offered a case rather than guess. **Caveat:** I wrote these messages and added synonyms after seeing early misses, so the real-world rate will be lower. Add real client phrases to `user_symptoms` and `synonyms.csv` from support tickets and re-run `python -m eval.run`.

## Verifying what the bot says
- Every answer that quotes the pack carries its evidence: the exact records used, as file + row (`error_codes.csv, E101`) or file + version + paragraph for policies. The client UI shows them under **Verify this answer**; the API returns `evidence` and the data `pack` version.
- Before an answer is shown, `composer.verify` checks that every error code, number and numbered step in it appears in the cited records. If not, the bot declines and logs the gap instead of showing it.
- Every answer is stored with its evidence and the data version in the `answers` table (admin app > **Answer audit**, searchable by code or policy id), so a past answer can be checked against the data that produced it.
- `python -m helpbot.verify` asks about every error code, issue and fee and writes `docs/verification_report.csv` (source row, what the bot cited, verified yes/no) for a person to sign off. Rerun it after every data change.

## Roman Urdu
Roman Urdu is detected automatically (and stays sticky). Everything the bot says has a Roman Urdu version. Fix steps and titles are shown in Roman Urdu when the pack has the optional columns `meaning_roman`/`fix_steps_roman`/`escalate_roman` (error codes) and `title_roman`/`steps_roman`/`escalate_roman` (issues); otherwise they fall back to English. Matching uses `keywords_roman`, `phrases_roman` and `synonyms.csv` with spelling tolerance. `python -m helpbot.verify` checks the Roman Urdu text against its source row too (114 checks). All Roman Urdu wording and spellings were written by the developer and need native-speaker review.

## Fake test database
`knowledge_pack/error_codes.csv` (40 codes), `issue_catalog.csv` (15 issues) and `batch_status.csv` (32 batches across 4 fictional clients) are generated by `python data/make_fake_db.py`. They are placeholders: replace these three files with real data after the bot is verified. Tests check that every code is answered and every batch is visible only to its own client.

## Email setup (tickets to teams and a copy to the client)
1. Fill the SMTP settings in `.env` (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`). For Gmail: host `smtp.gmail.com`, port `587`, and an **app password** (Google Account > Security > 2-step verification > App passwords), not your normal password. In a company, use the mail relay your IT team provides.
2. Put the real team addresses in `knowledge_pack/teams.csv` (`email`, optional `webhook_url` for Teams/Slack, `escalation_manager` is copied on critical cases).
3. Test with one real message to yourself: `python -m helpbot.send_test you@example.com` (sends a team copy and a client copy to that address only).
4. Go live: set `notifications: mode: live` in `knowledge_pack/config.yaml` (default is `dry_run`, which only records what would be sent). The client copy is sent when the portal passes the client's `email` in its signed token (the demo chat has an email box).
5. Failures never pass silently: the case is saved, the admin queue shows "Notification failed" with the error, and the client is told the alert is being retried.

## Docker
`docker compose up --build` starts the API (8000), client chat (8501) and admin (8502) from one image, bound to 127.0.0.1. Secrets come from `.env`; edit `knowledge_pack/` on the host and press Reload in the admin app; cases and the audit log live in the `helpbot-data` volume (back it up). Put an HTTPS reverse proxy in front before exposing anything. Not yet built or run: Docker is not installed on the development machine.

## Test agent (simulated clients)
`python -m eval.agent [--seed N] [--llm]` runs ~100 whole conversations: messy wording, typos, rambling, Roman Urdu and Urdu, injection attempts,
cross-client probes, money-action demands, OTP/CNIC leaks. It answers the bot's questions like a client would, and judges each conversation
(no promises or credential requests, no echoed secrets, urgent cases only after consent and to the right team, no leaks, no loops, right topic).
Failures are written to `eval/agent_report.md`. Try several seeds. `--llm` adds complaints written by Gemini (needs a valid key).

## Screenshots
The chat box accepts a PNG/JPG/WEBP. `helpbot/vision.py` re-encodes it (drops metadata), reads the text with OCR (RapidOCR on the server, Apple Vision on a Mac), masks identifiers, shows the client what was read, and sends the text through the normal pipeline, so answers are still quoted from the pack. Limits: 5 MB, 3 pictures per chat (`limits.max_images_per_session`). If no reader is installed or no text is found, the bot asks the client to type the error.

## It is a support assistant, not only a payments bot
Ask it how anything works ("who can approve a batch?", "what is maker-checker?", "where do I find statements?"), ask yes/no questions ("can I upload a CSV?"), report a problem, or ask for a person. Process knowledge lives in `knowledge_pack/faq/*.md` (one paragraph per question, starting with the question); add paragraphs there to teach it new topics. Problems still use `issue_catalog.csv` and `error_codes.csv`; limits and fees use `limits_fees.csv`.
