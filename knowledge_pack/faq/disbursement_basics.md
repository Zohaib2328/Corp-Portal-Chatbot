---
doc_id: FAQ-001
title: How disbursement batches work
team: OPS
audience: client
language: en
version: 1
---
A disbursement batch goes through Upload, Validation, Maker submission, Checker approval, Processing and Completed. A batch can be Completed, Partially Completed (some rows failed) or Rejected (the whole file failed validation).
After validation you can download a row-level error report. Fix only the failed rows and upload them as a new batch. Never re-send rows that were paid, or they will be paid twice.
The payroll processing cut-off is shown in the limits table. Batches approved after the cut-off are processed in the next cycle.
