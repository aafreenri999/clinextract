# ClinExtract Datasets

> **Status**: `pending` — Dataset sources, licenses, versions, and checksums will be verified and recorded in Milestone M1 (`m1-data-eval`).

## Planned Public Corpora

| Dataset | Role | Source & Version | License | Checksum | Status |
|---|---|---|---|---|---|
| MACCROBAT | Primary train / val / test (document-level splits) | `pending` | `pending` | `pending` | `pending` |
| BC5CDR | Held-out OOD test (`CONDITION` only; `CHEMICAL` excluded from headline) | `pending` | `pending` | `pending` | `pending` |
| NCBI-Disease | Held-out OOD test (`CONDITION` only) | `pending` | `pending` | `pending` | `pending` |
| MTSamples | Unannotated qualitative demo & error analysis only | `pending` | `pending` | `pending` | `pending` |

## Out-of-Scope Corpora
- **MIMIC-III / MIMIC-IV**: Explicitly out of scope (see `docs/DECISIONS.md` D2). No patient data (PHI) may ever be committed, logged, or sent to external APIs.

## Label Mapping & Preprocessing Notes
- Unified entity types: `CONDITION`, `MEDICATION`, `DOSAGE`, `SIGN_SYMPTOM`, `PROCEDURE`, `DATE_OR_DURATION`.
- Detailed source-to-unified label mappings and split manifests will be documented here in M1.
