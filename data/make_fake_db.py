"""Regenerates the FAKE error/issue/batch data used for testing. All values are fictional.
Run: python data/make_fake_db.py   (overwrites error_codes.csv, issue_catalog.csv, batch_status.csv in knowledge_pack/)
Replace those three files with real data later; nothing else needs to change."""
import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from roman_content import ERR, ISS  # noqa: E402

PACK = Path(__file__).resolve().parent.parent / "knowledge_pack"

# code, meaning, cause, fix_steps (split on ';'), escalate_if
ERRORS = [
 ("E101","Invalid wallet or account number format","A row has the wrong length or non-numeric characters","Download the row-level error report; correct the number in the listed rows; re-upload and re-validate","More than 5% of rows fail after correction"),
 ("E102","Duplicate payment reference","Two rows share the same reference ID inside the file","Make each reference ID unique within the file; re-upload",""),
 ("E103","Beneficiary name mismatch","Name in file differs from the name registered on the wallet or account","Confirm the name with the beneficiary; update the file; re-upload","Beneficiary insists the details are right"),
 ("E104","Beneficiary wallet inactive or restricted","The wallet is dormant or restricted","Ask the beneficiary to reactivate through their provider; resubmit those rows only",""),
 ("E105","Beneficiary wallet not found","No wallet exists for the number supplied","Check the number with the beneficiary; correct the row; resubmit that row only",""),
 ("E106","Amount is zero or negative","A row has an amount of 0 or a minus sign","Correct the amount in the listed rows; re-upload",""),
 ("E107","Amount has invalid decimals","More than two decimal places or a comma used as decimal mark","Use a dot and at most two decimals; re-upload",""),
 ("E108","Beneficiary on internal block list","The beneficiary is blocked by risk or compliance screening","Do not retry; the Compliance team must review","Always escalate; do not resubmit"),
 ("E109","Missing mandatory column value","A required field such as name, number or amount is empty","Fill the empty fields shown in the error report; re-upload",""),
 ("E110","Unsupported date format","Payment date is not in YYYY-MM-DD format","Change the date column to YYYY-MM-DD; re-upload",""),
 ("E111","Beneficiary CNIC mismatch","CNIC in the file does not match the CNIC registered on the wallet","Confirm the CNIC with the beneficiary; correct the row; resubmit","Mismatch persists after confirmation"),
 ("E112","Beneficiary provider temporarily unavailable","The receiving provider is not responding","Wait for the next processing cycle; failed rows are retried automatically by the system","Still failing after 4 hours"),
 ("E201","Insufficient funds in funding account","Funding balance is below batch total plus fees","Top up the funding account; resubmit the batch before the cut-off time","Top-up made but batch still blocked"),
 ("E202","Daily or per-transaction limit exceeded","Batch total or one amount is above the configured limit","Split the batch or ask your admin to raise the limit through your Relationship Manager",""),
 ("E203","Monthly limit exceeded","Cumulative payments this month are above the client limit","Ask your Relationship Manager to review the monthly limit",""),
 ("E204","Fee could not be calculated","Fee schedule missing for the payment type","Contact Relationship Management to confirm the fee schedule","Always escalate"),
 ("E205","Funding account frozen or restricted","The funding account has a hold placed on it","Contact your Relationship Manager; the hold is not controlled from the portal","Always escalate"),
 ("E301","Awaiting checker approval","Maker submitted; no checker has approved","Ask a user with the checker role to approve; check the approver is active","No active checker exists"),
 ("E302","Maker and checker are the same user","Policy requires two different people","Have a second authorised user approve",""),
 ("E303","Approval expired","The batch was not approved before its validity window ended","Re-submit the batch and approve it within the window",""),
 ("E304","Approver lacks authority for this amount","The approver's limit is lower than the batch total","Use an approver with a higher limit or split the batch",""),
 ("E305","Approval rejected by checker","A checker rejected the batch","Open the rejection note; correct the batch; resubmit",""),
 ("E401","Whole file rejected - template mismatch","Columns or header row differ from the current template","Download the latest template from Upload > Templates; paste values only",""),
 ("E402","File too large","File has more rows than one upload allows","Split the file into smaller files within the row limit shown in the portal",""),
 ("E403","Unsupported file type","File is not CSV or XLSX","Save the file as CSV or XLSX; re-upload",""),
 ("E404","File contains hidden or special characters","Copy-paste from another system added invisible characters","Paste values only into the template; re-save as CSV UTF-8; re-upload",""),
 ("E405","Duplicate file detected","An identical file was already uploaded recently","Check the batch list before re-uploading to avoid paying twice","If you are unsure whether the first batch was paid"),
 ("E406","File upload timed out","Network interruption during upload","Check your connection; check the batch list first; upload again only if no batch was created",""),
 ("E501","Payment returned by beneficiary provider","Provider rejected after submission","See returned-payments report; correct details and resubmit; refunds follow the returns policy","Amount over the large-value threshold"),
 ("E502","Payment reversed by provider","Provider reversed a completed payment","Open the returned-payments report; confirm the beneficiary details; resubmit if correct","Amount over the large-value threshold"),
 ("E503","Settlement delayed","Settlement with the provider has not completed","Settlement follows the timetable in the portal; check again after the next cycle","Delay is past the timetable by 4 hours"),
 ("E504","Statement and batch totals differ","Failed or returned rows are excluded from the paid total","Compare the statement with the returned-payments report; list the differences","Differences remain after comparison"),
 ("E601","Login failed - wrong credentials","Wrong user ID or password","Use Forgot Password; wait 15 minutes after repeated failures",""),
 ("E602","Account locked after failed attempts","Too many failed logins","Ask your company admin to unlock the user; or wait 15 minutes","Suspected unauthorised attempts"),
 ("E603","Security token not accepted","Token out of sync or expired","Re-sync the token as shown in Help > Token; ask your company admin if it still fails","Token is lost or shared"),
 ("E604","User lacks permission for this action","The user's role does not include this function","Ask your company admin to change the role",""),
 ("E605","Session expired","Idle timeout","Log in again; start the action again",""),
 ("E701","Portal temporarily unavailable","Platform issue or maintenance","Check the status banner; retry after a few minutes","Down for more than 15 minutes during a payroll window"),
 ("E702","Report could not be generated","Date range too large","Choose a shorter date range; try again",""),
 ("E703","Batch status not refreshing","Browser cache or a slow cycle","Refresh the page; log out and in; check the batch list","Unchanged after 2 hours"),
]

# how a client would describe it, with no code (pipe separated). Add real phrases from support tickets later.
SYMPTOMS = {
 "E101":"some account numbers are rejected|the number is wrong length|wallet number invalid|validation says number not valid",
 "E102":"same reference used twice|duplicate id in my file|file says reference already exists",
 "E103":"name does not match|beneficiary name different|name on file not same as wallet name",
 "E104":"employee wallet is not active|wallet closed or blocked|beneficiary account dormant",
 "E105":"wallet does not exist|number not registered|no wallet for this number",
 "E106":"amount is zero|negative amount|payment amount invalid",
 "E107":"decimal places problem|amount has too many decimals|comma in amount",
 "E108":"beneficiary is blocked|payment held for screening|rejected for compliance reasons",
 "E109":"some fields are empty|required column is blank|missing data in file",
 "E110":"date format error|date not accepted|wrong date in the file",
 "E111":"cnic does not match|id card number different|identity number mismatch",
 "E112":"receiving bank not responding|provider is down for some payments|payments failing only to one provider",
 "E201":"not enough balance|account has no money|funding is short|balance too low for the batch",
 "E202":"limit crossed|amount above our limit|payment too large for one transaction|daily limit reached",
 "E203":"monthly limit reached|we hit our monthly cap|month total too high",
 "E204":"fee not calculated|no fee shown|charges missing",
 "E205":"our account is frozen|funding account on hold|account restricted",
 "E301":"waiting for approval|nobody approved the batch|batch needs a second person|pending checker",
 "E302":"same person cannot approve|i submitted and approved it myself|maker and checker same user",
 "E303":"approval timed out|approval window passed|batch expired before approval",
 "E304":"approver cannot approve this amount|my approval limit is too low|not authorised for this value",
 "E305":"checker rejected my batch|batch was declined by approver|rejected with a note",
 "E401":"whole file refused|template is old|file rejected straight away|columns are different",
 "E402":"file is too big|too many rows in one file|upload says size exceeded",
 "E403":"cannot upload this file type|excel file not accepted|wrong file format",
 "E404":"strange characters in file|file looks fine but fails|pasted data rejected",
 "E405":"already uploaded this file|duplicate upload warning|same file again",
 "E406":"upload keeps spinning|upload timed out|connection dropped during upload",
 "E501":"payment came back|money returned after sending|beneficiary provider rejected",
 "E502":"completed payment was reversed|payment reversed later|money taken back by provider",
 "E503":"payment still not settled|settlement is late|money not reached yet but processed",
 "E504":"statement total does not match|numbers differ from the batch|reconciliation mismatch",
 "E601":"cannot log in|wrong password message|login not working",
 "E602":"account is locked|locked out after tries|too many attempts",
 "E603":"token not working|security code rejected|token out of sync",
 "E604":"i do not have access to this function|permission denied|menu option missing for my user|cannot see the button|option not visible to my user",
 "E605":"kicked out of the portal|session ended|had to log in again",
 "E701":"portal is not opening|site is down|maintenance page showing",
 "E702":"report will not download|statement failed to generate|report error",
 "E703":"status does not change|batch status not updating|still shows old status",
}
ISSUES = [
 ("ISS-001","Some rows failed in a salary batch","failed_disbursement","Batch shows Partially Completed; some employees not paid","Open Batch > Download error report; see error code per row; fix those rows only; upload a new batch with just the failed rows","If the same rows fail again with a valid code or the cut-off is near"),
 ("ISS-002","Batch stuck in Processing","pending_batch","Status unchanged for over 2 hours","Check the status banner; confirm funding is available; check approvals are complete; wait for the next processing cycle shown in the timetable","Unchanged after 4 hours or the payroll cut-off is within 90 minutes"),
 ("ISS-003","File upload rejected","file_upload_error","Upload fails immediately","Use the latest template; check header row and date format; remove blank rows; make reference IDs unique","Template is current and the file is still rejected"),
 ("ISS-004","User locked out","user_access","Cannot log in or token fails","Use Forgot Password; wait 15 minutes after repeated failures; ask your company admin to unlock","Suspected compromise or admin is also locked out"),
 ("ISS-005","Need a transaction statement","fees_statements","Need proof for reconciliation","Go to Reports > Statements; choose date range; download CSV or PDF","Statement totals do not match the batch totals"),
 ("ISS-006","Employee says salary not received but batch shows Completed","failed_disbursement","Batch Completed; employee reports nothing","Check the row in the batch detail; confirm the number and provider; ask the employee to check with their provider; check the returned-payments report","Row shows paid and the employee still has nothing after one working day"),
 ("ISS-007","Batch waiting for approval","approval_limits","Batch status Awaiting Approval","Ask a user with the checker role to approve; confirm that user is active; check their approval limit","No active checker or approver limit too low"),
 ("ISS-008","Funding account balance too low","insufficient_funds","Batch blocked with insufficient funds","Top up the funding account; resubmit before the cut-off","Top-up made but batch still blocked"),
 ("ISS-009","Add or change a portal user","user_access","Need a new user or role change","Company admin opens Users; adds the user; assigns maker or checker role; the user sets a password at first login","Admin cannot log in"),
 ("ISS-010","Fee questions","fees_statements","Fee on the statement looks wrong","Check the fee table for your tier and effective date; compare successful payments with the statement","Fee still differs from the table"),
 ("ISS-011","Beneficiary name mismatch","beneficiary_issue","Rows rejected for name mismatch","Confirm the registered name with the beneficiary; correct the row; resubmit only that row","Beneficiary insists the details are right"),
 ("ISS-012","Returned payments","failed_disbursement","Payments came back after being sent","Open the returned-payments report; correct the details; resubmit only returned rows; credits follow the returns timetable","Amount over the large-value threshold"),
 ("ISS-013","Download or upload template","file_upload_error","Not sure which template to use","Open Upload > Templates; download the current version; paste values only; do not rename columns","Template link does not work"),
 ("ISS-014","Reconciliation help","fees_statements","Totals differ between our records and the portal","Use the batch report; separate paid, failed and returned rows; compare by reference ID","Differences remain after row-level comparison"),
 ("ISS-015","Portal slow or not loading","platform_outage","Pages slow or error 500","Check the status banner; clear the browser cache; try another browser; retry after a few minutes","Down for more than 15 minutes during a payroll window"),
]
PROVIDERS = ["PKR"]
STATUSES = [("Completed", 0), ("Completed", 0), ("Partially Completed", None), ("Processing", 0), ("Awaiting Approval", 0), ("Rejected", None), ("Returned", None), ("Completed", 0)]


def write(name, header, rows):
    with open(PACK / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    write("error_codes.csv", ["code", "meaning", "cause", "fix_steps", "escalate_if", "user_symptoms", "meaning_roman", "fix_steps_roman", "escalate_roman"],
          [list(e) + [SYMPTOMS.get(e[0], "")] + list(ERR[e[0]]) for e in ERRORS])
    write("issue_catalog.csv", ["issue_id", "title", "category", "symptoms", "steps", "when_to_escalate", "title_roman", "steps_roman", "escalate_roman"], [list(i) + list(ISS[i[0]]) for i in ISSUES])
    rnd = random.Random(7)
    rows = []
    for client in ["CLIENT-A", "CLIENT-B", "CLIENT-C", "CLIENT-D"]:
        for n in range(1, 9):
            status, failed = rnd.choice(STATUSES)
            failed = failed if failed is not None else rnd.randint(1, 40)
            n_id = f"BATCH-{ord(client[-1]) - 64}{n:03d}"
            rows.append([client, n_id, status, f"PKR {rnd.randint(1, 95) / 10:.1f}M", failed, f"2026-12-0{rnd.randint(1, 8)} {rnd.randint(8, 17):02d}:{rnd.choice(['05', '20', '45'])}"])
    write("batch_status.csv", ["client_id", "batch_id", "status", "amount_masked", "failed_count", "updated_at"], rows)
    print(f"{len(ERRORS)} error codes, {len(ISSUES)} issues, {len(rows)} batches written to {PACK}")


if __name__ == "__main__":
    main()
