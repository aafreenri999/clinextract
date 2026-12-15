Project Brief: ClinExtract
Clinical note to validated, evidence-grounded FHIR JSON. Prepared for an autonomous engineering agent (Devin). Owner: Aafreen Rihana Sheik.
1. Mission
Build ClinExtract, a research-prototype system that converts unstructured clinical text into structured, schema-valid FHIR JSON, where every extracted item is traceable to a source span in the original note.
The project must demonstrate, with reproducible numbers, that the owner can train, benchmark, debug, and ship NLP/LLM models on high-stakes, messy data. Rigor of evaluation matters more than feature count. A finished, well-evaluated, honestly documented system beats a sprawling one.
This is a research prototype trained on public data. It is not a medical device and must never be presented as giving medical advice.
2. Success criteria (definition of done)
The project is complete when all of the following are true:
1.  Three extraction systems are implemented and evaluated on the same held-out test split with the same scoring code: (A) zero-shot LLM baseline, (B) fine-tuned clinical/biomedical BERT token classifier, (C) QLoRA-fine-tuned small open LLM that emits structured JSON directly.
2.  A results table reports entity-level precision, recall, and F1 (strict and relaxed match) per entity type and overall, for all three systems.
3.  A FastAPI service accepts a note and returns FHIR-style resources (Condition, MedicationStatement, and an Observation or timeline element where supported) that validate against the FHIR schema. Schema-validity rate is measured and reported.
4.  A grounding layer requires each extracted item to carry character offsets into the source note, verifies them, and flags ungrounded items. Grounded-extraction rate is measured and reported.
5.  A written error analysis covers at least 50 manually reviewed errors, categorized (negation, abbreviations, boundary errors, hallucinated entities, wrong attribute linking, and so on), with counts and examples.
6.  The system runs from a clean checkout via Docker with one documented command, and a demo UI works on sample public notes.
7.  The README contains the results tables, method description, reproduction instructions, limitations, and an honest disclaimer.
8.  All numbers in the README are produced by committed scripts. No metric may be written by hand or estimated.
3. Non-goals
• No clinical decision support, diagnosis, or treatment recommendation.
• No real patient data (PHI) in the repository, logs, or demo. MIMIC is optional and must never be committed or sent to external APIs.
• No claims of production readiness or regulatory compliance.
• No sprawling extras (multi-language support, EHR integrations, auth systems). Phase 2 items are strictly optional.
4. Constraints and working assumptions
• Compute: Devin's environment likely has no GPU. All training must be runnable on free Colab or Kaggle GPUs (T4/P100 class, roughly 15 GB VRAM). Devin should therefore deliver: (a) training scripts and Colab/Kaggle-ready notebooks that call those scripts, (b) CPU-only smoke tests on tiny data subsets proving each pipeline runs end to end, and (c) clear instructions for the owner to run full training and drop the resulting artifacts back into the repo or a Hugging Face Hub model repo.
• Language and stack: Python 3.10+, PyTorch, Hugging Face transformers, datasets, peft, trl, bitsandbytes, accelerate, seqeval, fhir.resources (or an equivalent schema validator), FastAPI, Pydantic, Gradio (or a minimal React UI), Docker, pytest, ruff.
• Licensing and data availability: dataset availability and licenses change. Before using any dataset, Devin must verify its current source and license, record it in docs/DATASETS.md, and flag anything that needs a data use agreement. Do not scrape or use data whose license forbids it.
• Reproducibility: fixed random seeds, pinned dependencies, config-driven runs (YAML), and logged metrics (Weights & Biases optional; plain JSON/CSV logs required).
• Autonomy boundaries: where a decision materially changes scope, model choice, or cost, Devin should document the decision in docs/DECISIONS.md and proceed with the default given here rather than blocking, unless it is blocked by missing access or credentials.
5. Data
All data sources below are starting points. Verify each before use.
Purpose
Source
Notes
Disease and chemical NER
BC5CDR, NCBI-Disease
Public biomedical NER corpora (PubMed abstracts). Good for entity detection baselines.
Clinical case-report NER with medications, dosages, signs/symptoms, dates, durations
MACCROBAT (clinical case reports, available via public repositories)
Closest public match to the target schema. Primary source for the extraction targets. Verify license and format.
Demo and qualitative testing
MTSamples (public sample transcribed medical notes)
Unannotated. Demo and error-analysis only, never for headline metrics.
Optional real-note validation
MIMIC-III/IV discharge summaries (credentialed access via PhysioNet)
Optional and gated. Must not block the project. Never commit data, never call external APIs with it, and only run local models on it.
Unified schema. Create a single internal annotation format (JSONL) with fields: doc_id, text, entities (list of {type, text, start, end, attributes}), where type is one of a small normalized set: CONDITION, MEDICATION, DOSAGE, SIGN_SYMPTOM, PROCEDURE, DATE_OR_DURATION, and attributes may include negated: bool where the source data supports it. Write adapters that convert each source corpus into this format, with unit tests verifying span offsets round-trip exactly (text[start:end] == entity text).
Splits. Split by document, never by sentence, to avoid leakage. Use fixed train/validation/test splits (for example 80/10/10) with a committed seed and a committed split manifest. The test split is touched only for final evaluation.
Preprocessing. Sentence segmentation, long-document chunking with overlap and offset remapping back to the full document, and de-duplication of near-identical documents across splits.
6. System design
6.1 Pipeline overview
Raw note, then chunker, then extractor (system A, B, or C), then span grounding and verification, then entity-to-FHIR mapper, then FHIR schema validation, then API response with evidence spans and flags.
6.2 Extractors
System A: zero-shot LLM baseline. Prompt an instruction-tuned open LLM (local small model) or, for non-sensitive public data only, a hosted LLM API, with a fixed prompt and a JSON schema, to extract entities from the test documents. Parse outputs robustly, count unparseable outputs as failures, and report the parse-failure rate. Keep the prompt, model name, and decoding settings in config.
System B: fine-tuned BERT token classifier. Fine-tune emilyalsentzer/Bio_ClinicalBERT and a PubMedBERT/BiomedBERT checkpoint (compare both) for BIO-tagged token classification on the unified entity types. Handle subword alignment and long inputs via sliding windows. Report seqeval metrics and also the project's own span-matching metrics (Section 7) so all systems are scored identically.
System C: QLoRA-fine-tuned small LLM emitting JSON. Fine-tune a small open instruction model in the 1B to 3B parameter range (default: a Qwen2.5 1.5B or 3B Instruct, or Llama 3.2 3B Instruct, whichever is license-compatible and fits free GPUs) using 4-bit QLoRA with peft and trl SFT. Training targets are JSON strings listing entities with their exact source text and character offsets, generated from the unified annotations. Use constrained or validated decoding where practical (for example, JSON-schema-guided generation) and post-validate. Record LoRA rank, learning rate, epochs, max sequence length, and training time. Provide a merged or adapter-only artifact plus a loading script.
6.3 Grounding layer
Every extracted item must include source_span = {start, end} and source_text. The verifier checks that note[start:end] equals source_text (exact), and otherwise attempts a bounded fuzzy re-alignment (documented tolerance). Items that cannot be aligned are marked grounded: false, excluded from the FHIR output by default (configurable), and counted in the grounded-extraction rate. This is the project's hallucination control and must be tested with adversarial unit tests (fabricated spans, shifted offsets, entities absent from the text).
6.4 Negation and assertion handling
Implement an assertion step so that "no chest pain" does not become an active Condition. Start with a rule-based approach (NegEx/ConText-style trigger rules, implemented in-repo with tests), and optionally compare against a learned approach if annotations allow. Negated, hypothetical, and family-history mentions should map to appropriate FHIR representations (for example, Condition.verificationStatus or exclusion) or be dropped, and the behavior must be documented. Measure negation errors explicitly in the error analysis.
6.5 FHIR mapping
Map extracted entities to FHIR R4 resources:
• CONDITION and SIGN_SYMPTOM to Condition (with code.text, verificationStatus, optional onset from linked dates).
• MEDICATION plus DOSAGE to MedicationStatement (with medicationCodeableConcept.text and dosage.text).
• PROCEDURE to Procedure.
• Dates and durations attach to the relevant resource where a link is confident, otherwise they are emitted in a timeline list with spans.
Use a Bundle of type collection as the response. Each resource carries an extension or note field referencing the source span so evidence is preserved. Do not invent standard terminology codes (SNOMED, RxNorm, ICD) in the core scope; free text in code.text is acceptable. Optional stretch: lightweight code lookup against a public terminology file, evaluated separately and clearly labeled.
Validate every produced resource with the FHIR schema validator. Track the schema-validity rate over the full test set, and fail loudly in tests if any emitted resource is invalid.
6.6 API and demo
• POST /extract accepts {text, system: "bert" | "llm" | "zeroshot"} and returns the FHIR Bundle, the raw entities with spans, grounding flags, and timing.
• GET /health and GET /models for status.
• Input size limits, request timeouts, and structured error responses.
• A Gradio (or minimal web) demo that highlights extracted spans in the note, shows the FHIR JSON, and clearly marks ungrounded items. A visible banner states: research prototype, not medical advice.
• No request bodies are logged by default, because input may contain sensitive text.
7. Evaluation protocol
All systems are scored by one shared evaluation module with unit tests.
Matching rules.
• Strict: entity type and exact character span both match.
• Relaxed: entity type matches and the spans overlap (document the overlap threshold).
Metrics.
• Precision, recall, F1 per entity type and micro/macro averages, for strict and relaxed matching.
• Attribute accuracy for medication-dosage linking and negation status.
• Schema-validity rate of FHIR output.
• Grounded-extraction rate (share of extracted items whose spans verify), and hallucination rate (extracted text not found in the note).
• JSON parse-failure rate (systems A and C).
• Latency (median and p95 per note) and model size, on a stated hardware configuration.
Required experiments.
1.  Main comparison table: A vs B vs C on the held-out test set.
2.  Ablations: BERT variant (Bio_ClinicalBERT vs PubMedBERT), LoRA rank, and training-set size (for example 25%, 50%, 100%) to show a learning curve.
3.  Out-of-distribution check: evaluate on a second corpus not used in training (for example train on case reports and test on a different corpus) and report the drop.
4.  Qualitative run on MTSamples with the error analysis (Section 8).
5.  Optional: if MIMIC access is granted, a local-only evaluation on a small manually reviewed sample, reported without any data leaving the machine.
Statistical hygiene. Report mean and standard deviation over at least 3 seeds for the BERT models where compute allows, and bootstrap confidence intervals on the test set for headline numbers. State clearly when only a single run was possible.
8. Error analysis (mandatory deliverable)
Produce docs/ERROR_ANALYSIS.md from at least 50 sampled errors drawn across all three systems. Categorize each (negation, abbreviation, boundary, wrong type, missed entity, spurious entity, hallucinated or ungrounded, attribute-link error, long-context failure), give counts per category per system, show 2 to 3 representative examples per category, and propose what would fix each. Include a short section on where the LLM and BERT systems disagree and why.
9. Repository structure
clinextract/
  README.md
  pyproject.toml / requirements.lock
  Makefile
  Dockerfile, docker-compose.yml
  configs/            # YAML configs per experiment
  data/               # gitignored; scripts download and prepare
  src/clinextract/
    data/             # adapters, unified schema, splits, chunking
    models/           # zero_shot.py, bert_ner.py, llm_lora.py
    grounding/        # span verifier, fuzzy aligner
    assertion/        # negation rules
    fhir/             # mappers, validators
    eval/             # metrics, matching, bootstrap CIs, reports
    api/              # FastAPI app
    demo/             # Gradio UI
  notebooks/          # Colab/Kaggle launchers only (thin wrappers)
  scripts/            # prepare_data, train_*, evaluate, make_tables
  tests/              # unit and integration tests
  docs/               # DATASETS, DECISIONS, ERROR_ANALYSIS, MODEL_CARD
  results/            # committed metric JSON/CSV and generated tables
10. Milestones and acceptance criteria
The project runs as seven sequential milestones (M0 to M6, about six weeks). Each one ends at a gate: every acceptance criterion must be met, with evidence, before the next milestone starts.
Execution protocol
1.  Work on one milestone at a time, on a branch named mN-<name>, and open one pull request per milestone.
2.  Before starting a milestone, re-read this brief and the previous milestone's PR, then log new assumptions in docs/DECISIONS.md.
3.  Tasks marked OWNER need a GPU, credentials, or a human decision. Devin prepares everything up to that point, writes the exact steps for the owner, and moves on to work that is not blocked.
4.  Each PR description contains: summary, acceptance-criteria checklist with evidence (command output, test results, file paths), metrics produced (file paths), owner actions needed, known issues, and decisions taken.
5.  Stop and ask the owner only when a dataset is unavailable or its license forbids use, a gate still fails after two honest attempts, or the scope would change. Otherwise proceed with this brief's defaults.
6.  Never fabricate results. If a training run has not happened yet, tables show pending, not placeholder numbers.
Roadmap at a glance
Milestone
Timing
Main output
Gate to pass
Owner-run step
M0 Setup
Days 1-2
Repo, CI, Docker skeleton
CI green on a clean checkout
None
M1 Data and evaluation harness
Week 1
Unified data, splits, shared scorer
Round-trip and scorer tests pass
None
M2 Baselines
Weeks 1-2
Systems A and B, launchers
Smoke tests pass; baseline table generated
Train BERT, run zero-shot on test
M3 Main model
Weeks 2-4
System C QLoRA pipeline
Smoke test passes; System C scored
Train QLoRA and ablations on a T4
M4 Grounding, negation, FHIR
Weeks 4-5
Verifier, negation rules, FHIR bundles
Adversarial tests pass; validity measured
Review negation sample
M5 API, demo, packaging
Weeks 5-6
FastAPI service, demo UI, Docker image
docker compose up works end to end
Confirm demo runs locally
M6 Results and documentation
Week 6
Tables, error analysis, model card, README
Every table regenerates from scripts
Review analysis, approve claims
M0: Setup (days 1-2)
Objective: a clean, reproducible skeleton that every later milestone builds on.
Tasks
1.  Create the repo layout from Section 9, with pyproject.toml, a pinned lockfile, ruff, pytest, and pre-commit.
2.  Add GitHub Actions CI that runs lint and tests on every push and pull request.
3.  Add Makefile targets: setup, lint, test, data, train-bert, train-llm, eval, tables, serve.
4.  Add a Dockerfile skeleton and docs stubs (DATASETS, DECISIONS, ERROR_ANALYSIS, MODEL_CARD).
5.  Commit this brief as docs/BRIEF.md, and copy the hard rules (Sections 2 to 4) into the top of the README.
Acceptance criteria: make setup && make test passes from a clean checkout; CI is green; docs/BRIEF.md and an initial plan in docs/DECISIONS.md exist.
M1: Data and evaluation harness (week 1)
Objective: trustworthy data and a single scorer, built before any model code.
Tasks
1.  Verify the current source and license of each dataset, and record them in docs/DATASETS.md.
2.  Write adapters for MACCROBAT, BC5CDR and NCBI-Disease, and a loader for MTSamples, all emitting the unified JSONL schema.
3.  Document the label mapping from each source's tags to the normalized entity types.
4.  Validate offsets for every entity: text[start:end] must equal the entity text.
5.  Create document-level train, validation and test splits with a committed seed and manifest, plus a de-duplication and leakage check.
6.  Build the chunker with offset remapping back to the full document.
7.  Build the shared evaluation module: strict and relaxed matching, per-type and micro/macro metrics, bootstrap confidence intervals, and a JSON report writer.
8.  Generate a dataset statistics report (documents, entities per type, per split).
Acceptance criteria: offset round-trip tests pass on all adapters; the split manifest is committed and shows zero document overlap between splits; the scorer reproduces hand-computed values on a toy example with known answers; the statistics report is committed.
M2: Baselines (weeks 1-2)
Objective: systems A and B running end to end, scored by the shared evaluator.
Tasks
1.  System A: build the zero-shot prompt (stored in configs/), robust JSON parsing, and a parse-failure counter. Use a local model by default. A hosted API is allowed only for public, non-sensitive data and only when enabled in config.
2.  System B: write the token-classification training script with BIO conversion, subword alignment and sliding windows, configurable for Bio_ClinicalBERT and PubMedBERT/BiomedBERT.
3.  Convert predictions from both systems into the unified format and score them with the shared evaluator.
4.  Add CPU smoke tests that train and evaluate on about 20 documents.
5.  Add thin Colab and Kaggle launcher notebooks that call the scripts, and write step-by-step run instructions.
OWNER: run full training for both BERT variants (3 seeds if time allows), run System A on the test split, and commit the results files or upload artifacts to the Hugging Face Hub.
Acceptance criteria: smoke tests pass in CI; after the owner run, results JSON exists for A and B; make tables produces the baseline comparison table; System B's seqeval scores agree with the shared evaluator's strict scores within a documented tolerance.
M3: Main model, QLoRA JSON extractor (weeks 2-4)
Objective: System C trained, decoded safely, and scored on the same test split.
Tasks
1.  Build the training-target generator that turns unified annotations into deterministic JSON strings. Default design: the model emits entity text plus a short left-context snippet for disambiguation, and the grounding layer computes character offsets, because LLMs are unreliable at counting characters. This refines Section 6.2; record it in docs/DECISIONS.md and test offset-in-target as an ablation only if time allows.
2.  Write the QLoRA training script (transformers, peft, trl, 4-bit) with config-driven model, rank, learning rate, epochs and maximum length. Log token-length statistics and state the truncation policy.
3.  Implement inference with schema-guided or validated decoding, strict parsing, and chunk-and-merge with de-duplication for long notes.
4.  Add a CPU smoke test using a tiny model, and a Colab/Kaggle notebook that runs a full T4 job.
5.  Prepare the ablation configs: LoRA rank and training-set size (25%, 50%, 100%).
OWNER: run the main training and the ablations, and push the adapter to the Hugging Face Hub.
Acceptance criteria: the smoke test passes in CI; System C predictions are scored by the shared evaluator; the parse-failure rate is reported; the main comparison table now includes A, B and C.
M4: Grounding, negation and FHIR (weeks 4-5)
Objective: every output item is verified, assertion-aware, and schema-valid.
Tasks
1.  Implement the span verifier: exact match, bounded fuzzy re-alignment, and grounded: false flagging with configurable exclusion.
2.  Write adversarial tests: fabricated entities, shifted offsets, text absent from the note, and repeated mentions.
3.  Implement rule-based negation and assertion handling (trigger terms, scope, terminators) with at least 30 test cases covering negated, hypothetical and family-history mentions.
4.  Implement the FHIR mappers for Condition, MedicationStatement and Procedure, a timeline list for unlinked dates, and a collection Bundle that carries source-span references.
5.  Validate every emitted resource with the schema validator, and fail tests on any invalid resource.
6.  Measure and report schema-validity rate, grounded-extraction rate, hallucination rate, and negation accuracy for all three systems.
OWNER: review a sample of about 50 negation outputs and confirm the rules behave sensibly.
Acceptance criteria: adversarial and negation tests pass; 100% of emitted resources validate on the test set, or each failure is listed with its cause; the grounding and validity metrics are committed as results files.
M5: API, demo and packaging (weeks 5-6)
Objective: the system runs from one command and can be demonstrated safely.
Tasks
1.  Build FastAPI endpoints POST /extract, GET /health and GET /models with Pydantic request and response models, input size limits, timeouts and structured errors.
2.  Make model loading config-driven, with a CPU-friendly default (System B) and System C optional.
3.  Build the demo UI with highlighted source spans, the FHIR JSON view, visible ungrounded flags, and the research-prototype banner.
4.  Disable request-body logging by default.
5.  Finish the Dockerfile and docker-compose.yml, and add API tests with the FastAPI test client.
6.  Add sample notes from public sources (verify the license) or clearly synthetic notes.
OWNER: run docker compose up locally and confirm the demo works.
Acceptance criteria: API tests pass in CI; docker compose up serves the demo; /extract returns a valid Bundle for every sample note; no note text appears in logs.
M6: Results and documentation (week 6)
Objective: reproducible results and honest documentation, ready to show.
Tasks
1.  Generate the final comparison table, the ablation tables, and the learning curve from committed results files.
2.  Run the out-of-distribution evaluation and report the drop.
3.  Write docs/ERROR_ANALYSIS.md from at least 50 categorized errors, with counts per system and proposed fixes.
4.  Write the model card and finish the README: pitch, architecture diagram, results, quick start, reproduction commands, limitations and the disclaimer.
5.  Run a clean-checkout reproducibility check, then tag release v1.0.
OWNER: review the error analysis and confirm every claim and number before using it on a resume.
Acceptance criteria: make tables regenerates every table in the README from committed scripts and results files; no hand-written metrics exist anywhere; the limitations and disclaimer sections are complete; a fresh clone reproduces the smoke-test results.
Optional phase 2 (Section 14) starts only after M6 is complete.
11. Engineering standards
• Type hints, docstrings on public functions, ruff and formatting enforced in CI.
• Tests for every module; target at least 80% coverage on data, eval, grounding, assertion, and fhir.
• Config-driven experiments, no hard-coded paths, and deterministic seeds.
• Small, reviewable commits with descriptive messages, and a short PR description per milestone.
• Secrets (API keys, tokens) only via environment variables, never committed.
• Large artifacts (model weights) go to the Hugging Face Hub or Git LFS, not plain git.
12. Documentation deliverables
• README: one-paragraph pitch, architecture diagram, results tables, quick start (Docker and local), reproduction commands for every table, limitations, ethics and disclaimer.
• MODEL_CARD.md: intended use, training data, metrics, known failure modes (for example negation, abbreviations, rare drugs), out-of-scope uses.
• DATASETS.md: source, license, access steps, and preprocessing notes per dataset.
• DECISIONS.md: dated log of design choices and trade-offs.
• ERROR_ANALYSIS.md: as specified in Section 8.
13. Risks and mitigations
Risk
Mitigation
Annotated data differs from the target schema
Normalize to a unified schema, document label mappings, and report per-type metrics so weak types are visible.
No GPU in the agent environment
Thin Colab/Kaggle launchers, CPU smoke tests, and clear owner-run steps.
LLM emits invalid or unparseable JSON
Schema-guided decoding, strict parsing, retry-free scoring that counts failures.
Offsets drift after chunking or tokenization
Central offset-remapping utilities with round-trip tests.
Data leakage between splits
Document-level splitting, committed manifest, de-duplication check.
License or access problems
Verify before use, document in DATASETS.md, and keep MIMIC fully optional.
Overstated claims
Numbers only from committed scripts, and a mandatory limitations section.
14. Optional phase 2 (only after M6 is complete)
Add a retrieval module that takes extracted conditions and retrieves supporting evidence from a public PubMed abstract index (FAISS plus Sentence Transformers, building on the owner's existing ResearchIQ pipeline), with citation-grounded answers evaluated on a public medical QA benchmark such as MedQA or PubMedQA against a no-retrieval baseline. This must be a separate module with its own evaluation and must not delay or alter the core deliverables.
15. What Devin should do first
1.  Read this brief fully and restate the plan, assumptions, and any blockers in docs/DECISIONS.md.
2.  Scaffold the repo and CI (M0).
3.  Verify dataset availability and licenses, and record findings in docs/DATASETS.md.
4.  Build the data adapters and the shared evaluation harness before any model code (M1). Evaluation correctness comes first, because every later result depends on it.
5.  Open one pull request per milestone, each listing what was verified and which steps require the owner to run GPU training.