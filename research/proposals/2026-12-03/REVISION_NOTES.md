# Revision notes and source checks

**Date:** 3 December 2026. **Basis:** [the supplied three-page proposal](../../sources/2026-12-03/Proposal.original.pdf), earlier project documents, and a focused primary-source refresh. This record explains the revised design; it is not a conference acceptance assessment.

## What is worth preserving

The source proposal makes a useful move from generic communication infrastructure to a specific measurable question: whether a discovery improves a recipient's downstream work. Its first-page hypotheses distinguish heterogeneity, predictability, and practical utility. Its third-page synthetic sandbox makes known predictive reference functions possible. The revised proposal retains the title, author order, ICML 2027 target, packet fields, counterfactual fork idea, and simple initial gain model.

The strongest candidate contribution is a tested relationship between recipient state, transfer predictability, and prospective policy value. Renaming a difference of scores or building an API wrapper would not establish that contribution.

## Changes to the design

| Source location | Issue | Revision |
| --- | --- | --- |
| Page 1, equation 1 | The horizon, budget convention, later exchanges, and replay state were underspecified. | Freeze visible state and messages; restore both arms identically; bound work and tools; no later sharing in local forks. |
| Page 1, related work | Skill utility, causal memory selection, and paired selective repair are closer than the short comparison implies. | Strengthen comparisons with Break It Down, SMV, MemOp, CMI, and BRIDGE; qualify the candidate gap. |
| Page 2, environment list | Several costly settings are named without one primary executable study. | Make synthetic prediction the first environment; choose one accessible external setting after the pilot. |
| Page 2, normalized domain gains | Scaling can conceal different task meanings and budgets. | Report native outcomes; use fixed positive scales/weights only for a declared aggregate. No universal ranking of domains. |
| Page 3, recover the relationship | Prediction error does not establish exact equation recovery or causal feature effects. | Use sealed predictive excess risk; treat symbolic recovery as a separate optional endpoint. |
| Page 3, five-feature regression | Ratings are fallible, overlapping measurements; contradiction need not be harmful. | Define an allowed-information rubric, audit it, regularize the predictor, and test limited interactions and recipient-state ablations. |
| Page 3, predictive metrics | Sign/ranking metrics against noisy effects can mislead. | Repeat continuations, define indifference, compare simple predictors, and prioritize prospective complete-policy value. |
| Throughout | Idealized mathematical headroom could be mistaken for observed sharing gain. | Label all worked calculations as analytic references and require actual agent forks for labels. |

The revised 432-continuation figure is a planned maximum for 24 development problems, two recipient checkpoints, three action arms, and three repeats. Candidate shortfalls reduce realized arms under a fixed rule. It is not a power calculation or an authorized paid batch. Earlier 288-run bilateral timing plans and large-budget illustrations remain historical alternatives, not totals to add together.

## Focused source refresh

These checks were performed against primary pages or repositories. No cited experiments were independently reproduced, benchmark datasets installed, or paid agent runs launched.

- **[Break It Down, Pass It On, v2](https://arxiv.org/html/2608.20274v2):** Feng, Bijoy, Balasubramanian, and Zhou; public preprint, version dated 16 October 2026. Section 6.2 and Appendix E.3 already study utility prediction and frozen high/low-utility library interventions. The revised proposal does not claim that downstream utility prediction or transfer interventions are absent from prior work.
- **[The Interaction Tax](https://arxiv.org/abs/2608.23541):** Ann, Liu, and Tan; submitted 24 August 2026. The arXiv comment claims ICML 2026 acceptance, while the [first author's site](https://summer-ann.com/) labels ICML 2026 Workshop. A matching main-proceedings entry was not established. Cite the arXiv paper and retain the venue discrepancy; do not silently upgrade its status.
- **[When Do Multi-Agent Systems Help?](https://arxiv.org/abs/2607.16133):** public arXiv record dated 17 July 2026. Its relay-compression trade-off supports a communication motivation, not a direct result about the proposed checkpoint-level discovery router.
- **[MCMA](https://aclanthology.org/2026.findings-acl.1535/), [SMV](https://ijcai.org/proceedings/2022/82), [MemOp](https://arxiv.org/html/2606.05646v2), and [CMI](https://arxiv.org/html/2605.17641v1):** primary pages reconfirm the important overlap. CMI's gold-answer/role-assisted selection is not a permissible online information source for our policy.
- **[Architecting the Research Loop](https://frank22lin.github.io/files/architecting-the-research-loop.pdf):** the user-supplied prior-work reference remains recorded. The direct PDF could not be inspected through the browsing tool, although its [public repository file](https://github.com/frank22lin/frank22lin.github.io/blob/main/public/files/architecting-the-research-loop.pdf) exists. This revision imports no numerical results or independently verified publication claims from that PDF. Existing island details in the project also derive from the previously inspected user-authored execution article.

This refresh is targeted to the supplied proposal. It does not replace the dated broad literature review or constitute an exhaustive December literature search.

## Benchmark access and scope

| Candidate | Verified access or scope constraint |
| --- | --- |
| [MLE-bench](https://github.com/openai/mle-bench) | Public harness; data need Kaggle credentials and task-specific terms. Prepared held-out splits are not Kaggle's private competition test labels. |
| [ScienceAgentBench](https://github.com/OSU-NLP-Group/ScienceAgentBench) | Scientific workflow components. The repository records a verified dataset/artifact update on 30 April 2026; evaluation assets are separately distributed, with restrictions on redistribution of extracted assets. Pin the chosen version. |
| [ResearchGym](https://anikethh.github.io/ResearchGym/) | Public research-task code; ICLR 2026 Agents in the Wild Workshop status, not a main-conference acceptance claim. GPU and long-episode requirements make it a later environment. |
| [DiscoveryBench](https://github.com/allenai/discoverybench) | Hypothesis-discovery tasks with open-answer evaluation. Verify that the chosen split's labels and scoring are accessible before promising a reproducible experiment. |
| [AstaBench](https://github.com/allenai/asta-bench) | Suite with heterogeneous components; full-suite assets are gated and literature/scoring tools require credentials. DiscoveryBench is one component, not an independent additional task source for evidence counting. |

## Organization and preservation

The original Downloads PDF and all seven pre-existing Markdown files remain unchanged. The source PDF is copied byte-for-byte under `research/sources/2026-12-03/`, alongside its extraction and provenance. Current proposal and examples use dated folders. A new root README supplies navigation without moving or renaming older artifacts.

The small standard-library reference checker verifies exact worked calculations only. No model-training code, agent harness, external benchmark download, or new model-run result is implied. Temporary drafts, rendered source pages, and the pre-change hash manifest remain at `/private/tmp/icml-proposal-upgrade-20261203-815a84_9/`; this is a working archive rather than a permanent research-data store.
