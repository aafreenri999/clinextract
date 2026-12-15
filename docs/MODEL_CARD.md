# ClinExtract Model Card

> **Status**: `pending` — Metrics and final model artifacts will be populated in Milestone M6 (`m6-results-docs`).

## Intended Use
ClinExtract is a research-prototype system that converts unstructured public clinical text into schema-valid FHIR R4 JSON with verified character-offset source spans. It is intended for NLP/LLM research and benchmarking only.

## Disclaimer & Out-of-Scope Uses
- **Not a medical device.** ClinExtract must never be used for clinical decision support, diagnosis, triage, or treatment recommendations.
- Not validated on real electronic health record (EHR) patient data or protected health information (PHI).
- Not certified for regulatory or production clinical deployment.

## Models & Hosting
- **System A (Zero-Shot LLM)**: Local instruction-tuned open LLM (default).
- **System B (BERT Token Classifier)**: Fine-tuned `Bio_ClinicalBERT` and `PubMedBERT`/`BiomedBERT` on MACCROBAT (`aafreenri6` private HF repo — `pending`).
- **System C (QLoRA LLM)**: `Qwen/Qwen2.5-1.5B-Instruct` 4-bit QLoRA fine-tuned on MACCROBAT (`aafreenri6` private HF repo — `pending`).

## Training Data
- MACCROBAT clinical case reports only (document-level splits). Details in `docs/DATASETS.md` (`pending` M1).
- BC5CDR and NCBI-Disease are strictly held out for OOD `CONDITION` evaluation.

## Evaluation Metrics
- All headline metrics: `pending` (produced by committed scripts into `results/`).

## Known Failure Modes
- `pending` — See `docs/ERROR_ANALYSIS.md` in M6 (expected areas: negation scope, clinical abbreviations, rare medications, span boundaries, long-context chunking).
