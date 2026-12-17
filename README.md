# R2-Neural

A purpose-built hybrid intelligence engine for R2-3PO, developed around small **already-trained** neural components and R2's native cognitive architecture.

The model foundation is deliberately lightweight; the resulting system is not necessarily lightweight in its cognitive capabilities. The project aims to integrate language comprehension and expression, basic visual perception, and reasoning primitives with R2's persistent memory, attention, associations, metacognition and experience-driven learning.

## Design commitments

- Begin with existing pretrained models or encoders, rather than require expensive training from scratch.
- Investigate multiple established architectures and select components on actual capability, licensing, resource use and integration evidence. No model family is selected yet.
- Minimize reliance on pretrained factual and cultural associations. Model-generated statements are not evidence that R2 acquired a fact or experienced an event.
- Preserve useful English language ability, visual perception and reasoning. A literal separation of language from all conceptual knowledge in pretrained weights is not an established capability; test the proposed separation operationally.
- Target the actual deployment machine: Intel Core i5-3470, GTX 1050 Ti (4 GB VRAM), approximately 16 GB system RAM, Linux. Validate real available memory, instruction support and compatible runtime versions.
- Integrate with the existing R2-3PO C interfaces and native source ownership. Maintain existing memory and behavior compatibility. Do not turn this into a separate chatbot.
- Develop and verify independently before replacing any deployed model or modifying R2's active development branch.

## Read in order

1. [READ_FIRST.txt](READ_FIRST.txt) — scope, continuity and working rules.
2. [Volume I: Foundation architecture](docs/workbook/R2_NEURAL_VOLUME_I.txt) — requirements and candidate engineering structure.
3. [Volume II: Model discovery and experiments](docs/workbook/R2_NEURAL_VOLUME_II.txt) — research protocol, model qualification and integration tests.

4. [Volume III: Initial model and hardware research](docs/workbook/R2_NEURAL_VOLUME_III.txt) — source-backed provisional candidates and execution constraints.
5. [Volume IV](docs/workbook/R2_NEURAL_VOLUME_IV.txt) — Donor source and extraction.
6. [Volume V](docs/workbook/R2_NEURAL_VOLUME_V.txt) — Frozen pretrained parameter contract.
7. [Volume VI](docs/workbook/R2_NEURAL_VOLUME_VI.txt) — Native reconstruction and resources.
8. [Volume VII](docs/workbook/R2_NEURAL_VOLUME_VII.txt) — Cognitive integration and experience authority.
9. [Volume VIII](docs/workbook/R2_NEURAL_VOLUME_VIII.txt) — Qualification and acceptance.
10. [Volume IX](docs/workbook/R2_NEURAL_VOLUME_IX.txt) — Original engine design and operator contracts.
11. [Volume X](docs/workbook/R2_NEURAL_VOLUME_X.txt) — Weight import, equivalence and development sequence.
12. [Research log](RESEARCH_LOG.txt) — recorded results and limitations.

## Reconstruction methodology

Write R2-Neural's own native engine, informed by published neural architectures and reference implementations. Import compatible frozen pretrained weights after establishing exact mathematical and tensor contracts. Whole-model inference is a reference control, not the final architecture. Direct donor code reuse is not the default. No additional training or learned alignment is part of the baseline. See Volumes IV–VIII.

## Status

Initial source research completed; one deterministic synthetic vision probe passed. No selected weights, pretrained inference results, functioning engine, target hardware benchmark, model training, or deployment claims yet. Next: qualified model artifacts and independent evaluation harness.

This repository is separate from the ongoing R2-3PO cognitive integration project. Existing R2 work continues independently. No automatic synchronization or integration is authorized.
