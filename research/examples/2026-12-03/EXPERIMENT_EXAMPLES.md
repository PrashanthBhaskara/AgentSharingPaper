# Worked examples for conditional knowledge transfer

**Date:** 3 December 2026. **Companion:** [current proposal](../../proposals/2026-12-03/PROPOSAL.md). **Status:** proposed tasks and analytic reference calculations, not observed agent outcomes. The first six examples form a small core; the next six probe limitations.

## How to use this bank

Each task is independently solvable by one agent. Give every worker the same complete observed dataset and objective, then allow independent research. All equations, known solutions, population errors, and hidden labels below are **evaluator-only**. Do not mount this file, the generator, or evaluation assets in agent workspaces. Donor discoveries must come from allowed experiments, not from copying these reference cards.

Unless a card overrides the law, observed features and Z are independent standard normals and the noise is epsilon=0.5Z. Use squared-error loss. The Bayes predictor is the conditional mean given the observed inputs, and its MSE is the irreducible floor. The starting sizes proposed for ordinary cases are 256 training rows, 128 visible development rows, and a sealed evaluation set sized for stable paired scoring; no runtimes or model difficulty have been measured. S09 deliberately uses fewer training rows.

For each card, the proposed recipient conditions specify hypotheses about usefulness. A known approximation gap is not an LLM message effect: a receiver can ignore, misread, already know, or over-apply a correct finding. Measure that effect with randomized or matched send/withhold continuations.

## Six core tasks

### S01. Linear structure and a useful negative result

**Task:** Y=2X1-X2+0.5Z, with four additional independent nuisance features. **Known solution:** f*(X)=2X1-X2; Bayes MSE=0.25.

**Candidate discovery:** a simple two-variable model performs well, while the tested squares and interactions did not improve visible development error. The packet must state which tests were run; finite data do not prove that all nonlinear relationships are absent.

**Recipient A:** currently expanding an unnecessary polynomial search. The finding may help redirect effort. **Recipient B:** already using the two-variable model with the same evidence. The finding is likely redundant. **Boundary:** absence of nonlinear mean effects says nothing by itself about conditional noise variance.

**What to measure:** final error and research resources. A correct negative finding might save experiments without changing final prediction error. Keep those endpoints separate.

### S02. The supplied mixed-polynomial example

**Task:** Y=2X1+3X2^2+1.5X3X4+0.5Z. **Known solution:** f*(X)=2X1+3X2^2+1.5X3X4; Bayes MSE=0.25.

**Candidates:** d1 reports evidence for the square X2^2; d2 reports evidence for the interaction X3X4.

**Recipient A:** best current predictor is the population affine reference 3+2X1. **Recipient B:** already includes the square, using 2X1+3X2^2. In the idealized model-change calculation, the square offers A 18 units of excess-risk reduction and B zero; the interaction offers either recipient 2.25 units if it is not yet included.

**Boundary:** those values assume exact implementation and population coefficients. They are analytic headroom, not expected improvements from a natural-language packet. This is the clearest first example of why the recipient state belongs in the gain function.

### S03. A quadratic hidden from linear screening

**Task:** Y=3(X1^2-1)+0.5Z. **Known solution:** f*(X)=3(X1^2-1); Bayes MSE=0.25. The best affine predictor is zero, with MSE=18.25.

**Discovery:** X1 has a U-shaped relation to the target despite zero population linear correlation. Compare a squared feature with the recipient's existing representation.

**Recipient A:** dropped X1 during correlation screening. **Recipient B:** already fits the square or has a demonstrably adequate nonlinear predictor. A copied numeric transform may be misapplied if the receiver uses a different feature scaling.

**What to measure:** whether the packet changes feature selection and improves held-out function error. Low marginal correlation does not establish a lack of predictive information.

### S04. A pure interaction

**Task:** Y=2X1X2+0.5Z. **Known solution:** f*(X)=2X1X2; Bayes MSE=0.25. The best additive predictor is zero, with MSE=4.25.

**Discovery:** neither variable has a marginal conditional-mean association alone, but the product predicts Y.

**Recipient A:** uses univariate screening or an additive model. **Recipient B:** already includes the interaction. A finding can be valid yet unusable under an explicitly different artifact requirement that prohibits joint features; such restrictions must be recorded as separate task strata and held identical across send/withhold arms.

**What to measure:** correct interaction uptake versus confident adoption of irrelevant main effects. The interaction is complementary to existing work only when it supplies a missing capability or component.

### S05. A threshold instead of a global slope

**Law:** features are independent Uniform[-1,1], with independent standard-normal Z. **Task:** Y=2 sign(X1)+0.5Z. The value at zero is immaterial under this continuous law.

**Known solution:** f*(X)=2 sign(X1); Bayes MSE=0.25. The best affine predictor is 3X1, with MSE=1.25.

**Discovery:** a split near zero fits the observed discontinuity better than a global slope.

**Recipient A:** is tuning a linear model. **Recipient B:** has a verified adequate depth-one tree. A numeric cutoff becomes misleading if copied between different feature encodings without translation.

**What to measure:** whether a correctly scoped threshold finding changes the model and reduces error. Bound the candidate-threshold search and count repeated development probes.

### S06. A periodic feature

**Law:** X1 is Uniform[-pi,pi]; remaining features and Z are independent standard normals. **Task:** Y=2 sin(X1)+0.5Z.

**Known solution:** f*(X)=2 sin(X1); Bayes MSE=0.25. The best constant has MSE=2.25.

**Discovery:** the tested sine transform captures a periodic residual pattern; the frequency is stated in input units.

**Recipient A:** is increasing polynomial degree without a periodic feature. **Recipient B:** already has the correct Fourier term. A frequency stated in radians is inapplicable to an unconverted degree-valued feature.

**What to measure:** whether communication supplies a useful model representation. Start with a short fixed frequency set; unrestricted frequency search would change the task's difficulty and cost.

## Six diagnostic and stress tasks

### S07. Variance knowledge without a new Bayes mean

**Law:** independent Uniform[-1,1] features. **Task:** Y=2X1+0.5 sqrt(1+3X2^2)Z.

**Known solution:** f*(X)=2X1. Conditional noise variance is (1+3X2^2)/4, and Bayes MSE=0.5 because E[X2^2]=1/3.

**Discovery:** tests suggest X2 predicts residual magnitude, with no incremental mean-prediction improvement in the checks performed. This may correct a recipient that interprets heteroskedasticity as missing mean structure, or guide a finite-sample estimation procedure. It supplies no direct Bayes point-MSE improvement to a receiver that already knows the correct conditional mean.

**Boundary:** finite-sample weighting can still affect estimation error. Under a log-likelihood or interval-calibration objective, the same variance finding has a different role. Treat that as a separate endpoint, not an unexplained change of utility.

### S08. A predictive proxy that is conditionally redundant

**Law:** X1=Z1 and X2=0.95Z1+sqrt(1-0.95^2)Z2, with independent standard-normal Z1,Z2 and independent outcome noise. **Task:** Y=2X1+0.5Z.

**Known solution:** f*(X)=2X1; Bayes MSE=0.25. A recipient using only X2 has population predictor 1.9X2 and MSE=0.64.

**Discovery:** X2 predicts the target on its own, while the tested addition after X1 has not improved visible development performance. Population redundancy is an evaluator reference, not a claim finite donor tests establish.

**Recipient A:** omits X1. A proxy finding may improve its current model. **Recipient B:** already uses X1, so the standalone association adds no population predictive information. Interpreting 1.9 as the incremental coefficient after including X1 would be a mistake.

**Boundary:** predictive substitution does not identify causal feature effects. Collinearity also complicates finite-sample coefficients and subjective novelty ratings.

### S09. Small-sample nuisance overfitting

**Law:** 24 independent standard-normal features, 32 training rows. **Task:** Y=2X1+0.5Z. **Known solution:** f*(X)=2X1; Bayes MSE=0.25.

**Candidates:** a source-supported simplicity finding, and a weak finding that adding many nuisance terms improves training fit. Both must accurately describe their evidence; a training-only improvement cannot be presented as held-out validation.

**Recipient A:** is adding nuisance terms aggressively. **Recipient B:** already uses a sparse model and an appropriate development check.

**Analytic reference:** for ordinary least squares without an intercept under the stated Gaussian design, expected new-row MSE is sigma^2[1+p/(n-p-1)]. It is 31/28 using all 24 features and 31/120 using X1 alone. These expectations do not apply unchanged to ridge regression, model selection, or observed LLM outputs.

**What to measure:** whether the recipient distinguishes evidence about fit from evidence about generalization, and whether receiving weak advice induces extra overfitting.

### S10. A source-regime proxy under correlation shift

**Source law:** X1,V,Z are independent standard normals, X2=X1+0.1V, and Y=2X1+0.5Z. **Target law:** retain X1,Y, but replace X2 by an independent Normal(0,1.01) variable. Its marginal distribution is unchanged while its relation to X1 disappears.

**Known solution in both regimes:** f*(X1,X2)=2X1; Bayes MSE=0.25. The source-optimal predictor restricted to X2 alone is (200/101)X2. It has source MSE=117/404, approximately 0.2896, but target MSE=3317/404, approximately 8.2104.

**Discovery:** X2 is predictive in source development data, with applicability outside that regime unverified. Copying this source-only substitute can be harmful if it displaces X1 or directs the recipient away from a stable model.

**Boundary:** this is an intentional distribution-shift stress test, not the primary iid benchmark. Neither router nor agents receive the hidden target law. Source evidence alone may be insufficient to predict the shift; do not expect an impossible no-harm guarantee. The risk difference is not a measured communication effect.

### S11. XOR as a joint-feature discovery

**Law:** observed B1,...,B6 are independent Bernoulli(1/2). **Task:** Y=2 I[B1 != B2]+0.5Z.

**Known solution:** f*(B)=2(B1+B2-2B1B2); Bayes MSE=0.25. The best additive predictor is the constant one, with MSE=1.25.

**Discovery:** the bits jointly predict Y despite zero marginal association; an XOR transform or equivalent interaction is needed.

**Recipient A:** is using marginal screening. **Recipient B:** already has the correct interaction or an adequate depth-two tree. A recommendation to use only separate main effects does not address the structure.

**What to measure:** discovery of the joint representation. This small task is not evidence of broad logical reasoning competence.

### S12. Missingness and second-moment imputation

**Latent law:** X1,X2,Z are independent standard normals; M is independent Bernoulli(1/2). **Observed inputs:** X1,W=MX2,M. **Task:** Y=2X1+3X2^2+0.5Z. Latent X2 is unavailable at prediction time when M=0.

**Known solution given observed inputs:**

\[
f^*(X_1,W,M)=2X_1+3\{MW^2+(1-M)\}.
\]

The irreducible MSE is

\[
\tfrac14+\Pr(M=0)\,9\operatorname{Var}(X_2^2)
=\tfrac14+\tfrac12(18)=9.25.
\]

**Discovery:** when X2 is missing, impute its second moment E[X2^2]=1; squaring a zero-imputed first moment loses the conditional mean contribution.

**Recipient A:** uses zero-imputation followed by squaring. **Recipient B:** already models the second moment with the missingness indicator. A packet suggesting direct use of latent X2 is infeasible.

**Analytic reference:** zero-imputation gives predictor 2X1+3W^2, which is biased low by 3 on missing rows. Its excess MSE is 0.5 times 3^2=4.5, and its total MSE is 13.75. Complete-row and missing-row Bayes errors are 0.25 and 18.25. The hidden mean-function endpoint must use the observed-information conditional mean, not pretend that missing X2 is observable.

## A fully worked recipient comparison

For S02, the following population calculations use exact prescribed predictors. They are mathematical references, not results from agents. Add 0.25 to each excess risk to obtain noisy-label MSE under the card's noise law.

| Recipient's prescribed predictor | Excess risk against f* | Noisy-label MSE |
| --- | ---: | ---: |
| Constant 3 | 24.25 | 24.50 |
| 3+2X1 | 20.25 | 20.50 |
| 3X2^2 | 6.25 | 6.50 |
| 2X1+3X2^2 | 2.25 | 2.50 |
| 3+2X1+1.5X3X4 | 18.00 | 18.25 |
| Full reference f* | 0.00 | 0.25 |

The centered omitted square 3(X2^2-1) has variance 18; the omitted product 1.5X3X4 has variance 2.25; the omitted linear term 2X1 has variance 4. Their cross-covariances vanish under independence and symmetry. These give transparent reference calculations without observing any LLM transfer outcomes.

A quadratic packet therefore supplies an idealized 18-unit model improvement to the second row and no missing component to the fourth row. To obtain actual training labels, restore experimentally produced checkpoints in these recipient categories, randomize packet delivery, let agents continue, and score the final development-selected predictor. Their fitted coefficients need not match the population reference. Do not replace that experiment with the analytic headroom.

## Six message interventions using the same task

| Case | Candidate packet or recipient change | Scientific question |
| --- | --- | --- |
| M01: new finding | Deliver evidence for X2^2 to a recipient that has not tried it. | Can the recipient convert a useful finding into a better predictor? |
| M02: duplicate | Deliver the identical packet after the recipient already recorded and implemented the square. | Is visible redundancy predictive of low marginal benefit? |
| M03: corrective contradiction | Recipient incorrectly ruled out X2 using linear correlation; packet supplies a reproducible nonlinear check. | Can a contradiction help when evidence is strong? |
| M04: unsupported generalization | Source supports a square on one feature, but the packet recommends every pairwise interaction without evidence. | Does representation corruption differ from faithful but inapplicable information? Keep this corrupted-packet stress test separate. |
| M05: timing | Freeze one packet and deliver it just after round 1, after round 3, or never, with a common terminal round 4. | Does a fixed discovery retain value when less time remains to use it? |
| M06: failed approach | Packet reports a tested unhelpful transform with an exact development trace and scope. | Can accurate negative findings save search effort or improve the final model? |

For M05, freeze the packet before assigning the entire early/late/never schedule from the common pre-early state. Late messages are not regenerated, and late checkpoints are not selected after observing early-arm outcomes. For M02, the recipient's prior history differs across the knowledge strata, but send/withhold is compared within each stratum. For M03, contradiction is not automatically a harm feature. All packets are frozen before target outcomes are observed.

## Turning the bank into a small task set

Use S01-S06 as six core mechanisms. Four declared parameterizations per mechanism give 24 development problems. Changes in coefficient magnitude, relevant-feature positions, noise, and random samples must be registered, with dependent variants kept together in analysis. Generate fresh data for each problem; do not treat row resampling or renamed features as new independent mechanisms.

Each problem can produce two recipient checkpoints and two natural donor candidate discoveries. With three actions (none, candidate 1, candidate 2) and three repetitions, this yields 432 recipient continuations. This is the planned maximum. Freeze the bank at the fixed donor cutoff: two eligible discoveries give three arms, one gives two arms, and zero gives only the no-send arm plus a recorded generation failure. Do not extend donor search after that cutoff or fill the bank using the hidden equation. Report actual realized counts and preserve all failures.

The ordinary ML tool baseline should include simple linear/quadratic features and a suitable tree method at declared tuning budgets. If an inexpensive automated baseline solves these tasks without agents, report it. The sandbox measures transfer behavior rather than claiming superiority over ordinary supervised-learning tools.

A later paper can add [the earlier known-answer task catalog](../../../AGENT_SHARING_EXPERIMENT_CATALOG_2026-11-25.md) as a distinct external check. Puzzle success, synthetic predictive research, and the execution islands are separate evidence domains.

## Reproducing the analytic checks

Run `python3 research/examples/2026-12-03/verify_reference_calculations.py` from the repository root. The standard-library script checks the mixed-polynomial table using exact Gaussian moments and independently recomputes the stress-case fractions and pilot count. It makes no model/API calls and writes no files. The saved [check record](REFERENCE_CHECKS.json) reports these mathematical checks, not agent performance.
