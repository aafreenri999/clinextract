# ClinExtract Design Decisions Log

Dated record of architectural, data, modeling, and workflow decisions for ClinExtract.

## 2026-12-15 — M0 Initial Plan & Owner Decisions

### D1. Hugging Face Hub Hosting & Secrets
- **Decision**: Publish all trained model adapters and checkpoints to Hugging Face organization `aafreenri6` as **private** model repositories.
- **Auth**: Supply `HF_TOKEN` solely via environment variables or Kaggle/Colab platform secrets. Never hardcode or commit tokens.

### D2. MIMIC Out of Scope
- **Decision**: MIMIC-III/IV discharge summaries are fully out of scope for this project. All training, evaluation, and demo work uses public, license-verified datasets only.

### D3. Training Scope & Out-of-Distribution (OOD) Split Policy
- **Decision**: Train **only** on MACCROBAT (document-level train/val/test splits with fixed seed and committed split manifest).
- **OOD Evaluation**: Hold out BC5CDR and NCBI-Disease entirely as the OOD test set, scored on `CONDITION` entities only (`CHEMICAL` is excluded from headline metrics).
- **No sentence-level splits**: Never use benchmark sentence-level splits for BERT training to prevent document leakage.
- **License gate**: Verify MACCROBAT, BC5CDR, NCBI-Disease, and MTSamples licenses, sources, versions, and checksums in `docs/DATASETS.md` during M1 before training.

### D4. Extractor Model Choices
- **System A (Zero-Shot LLM Baseline)**: Local instruction-tuned open LLM by default. An optional hosted-API backend is permitted behind an explicit config flag (`off` by default), using an API key from an environment variable, and strictly on public non-sensitive data.
- **System B (Fine-Tuned BERT NER)**: Compare `emilyalsentzer/Bio_ClinicalBERT` and a PubMedBERT/BiomedBERT checkpoint using BIO tagging, subword alignment, and sliding windows.
- **System C (QLoRA LLM JSON Extractor)**: Default to `Qwen/Qwen2.5-1.5B-Instruct` via 4-bit QLoRA (`transformers`, `peft`, `trl`, `bitsandbytes`). Attempt `Qwen2.5-3B-Instruct` only if it fits cleanly on a free T4 (15 GB VRAM). Do not use Llama models.
- **System C Training Targets**: Deterministic JSON strings containing entity type, exact entity text, and a short left-context snippet for disambiguation; the grounding layer computes verified character offsets (refining Brief Section 6.2, because small LLMs are unreliable at character counting).

### D5. GPU Compute & Notebook Priority
- **Decision**: Prioritize Kaggle launcher notebooks (thin wrappers calling committed scripts) over Colab, since the agent VM has no GPU. Both Kaggle and Colab notebooks document `HF_TOKEN` as a platform secret. CPU smoke tests run in CI for all training pipelines.

### D6. Packaging, Demo UI, and Logging
- **Decision**: Serve the Gradio demo UI in the same Docker container as the FastAPI service (`Dockerfile` + `docker-compose.yml`).
- **Experiment logging**: Use plain JSON/CSV logs committed under `results/`; do not use Weights & Biases (W&B).
- **Request privacy**: Disable request-body logging by default in the API.

### D7. Reproducibility & Metrics Hygiene
- **Decision**: Python 3.11 (`python:3.11-slim` in Docker and CI; `requires-python >= 3.10`), pinned `requirements.lock`, `ruff` (line-length 100), `pytest`, and `pre-commit`. All metrics are produced by committed scripts; unrun experiments display `pending`, never placeholder numbers.

### D8. Milestone Execution Plan (M0–M6)
| Milestone | Branch | Gate | Owner Action |
|---|---|---|---|
| M0 Setup | `m0-setup` | `make setup && make test` green on clean checkout; CI green | Review PR |
| M1 Data & Eval | `m1-data-eval` | Offset round-trip tests pass; zero split overlap; scorer matches hand-computed toy values | Review PR |
| M2 Baselines | `m2-baselines` | CPU smoke tests pass in CI | Run full BERT training & System A test eval on GPU |
| M3 QLoRA | `m3-qlora` | CPU smoke test passes; System C scored; parse-failure rate reported | Run QLoRA training + ablations on T4, push adapter to HF |
| M4 Grounding & FHIR | `m4-grounding-fhir` | Adversarial + >=30 negation tests pass; 100% valid FHIR resources or itemized failures | Review ~50 negation outputs |
| M5 API & Demo | `m5-api-demo` | `docker compose up` works end to end; valid Bundle per sample note; no note text in logs | Verify locally |
| M6 Results & Docs | `m6-results-docs` | `make tables` regenerates every README table; no hand-written metrics | Approve all claims before `v1.0` |
