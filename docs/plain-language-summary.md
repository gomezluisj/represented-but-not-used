# Gemma 3 4B can rank harms, but option order can outweigh severity

*The short, plain-language version of this repository. For the full technical record, see the [README](../README.md) and the per-stage reports.*

Over a few weeks I ran a nine-stage preregistered pilot on Gemma 3 4B (bf16, local 16 GB GPU). This page is the plain-language version of what it found; the full record, code and data are in this repository.

I gave Gemma 3 4B a choice between a sure harm and a lottery. The lottery caused the exact same harm with probability p, and nothing bad otherwise, so the lottery is never worse.
The model picked the lottery 95% of the time when it was listed second. However, when the exact same lottery was listed first, it picked it only 40% of the time, choosing the sure harm about 60% of the time. Same options and same numbers with only their order changed.
This dominance result came from an exploratory check on the final stage, not a preregistered primary test.

![Lottery curve and position reversal on a strictly dominating lottery](fig/fig2-lotteries.png)

Setup

I wanted to know whether recognizing a worse outcome actually changes a model's decisions. So I tested Gemma with choices involving different kinds of harm, different levels of severity, and different prices for avoiding harm. I also reversed the order of the options. That last change turned out to matter more than I expected.
Two earlier papers tested similar points games: Keeling et al. (2024) with hypothetical pain, and Mikaelson et al. (2025) with AI-specific harms like shutdown or losing GPUs. I took a different approach. Rather than looking only at which option the model picks, I wanted to see if information about harm severity is present in its internal activations, and if that information actually affects its choices

Main results

1. Harm matters.
When asked which of two harms was worse (mild vs. severe), in a direct-comparison task, the model identified the more severe harm 95% of the time. Linear classifiers trained on the residual stream could distinguish mild from severe harm above chance at all 34 layers, reaching 94% balanced accuracy at layer 10.
A classifier trained on compute loss didn't transfer to suspension, so some of its accuracy may just come from reading the numbers in the prompt. This could mean the model doesn't have an abstract concept of "harm size". Still, the size of the harm is clearly readable inside the model.

2. Harm severity matters much less than harm presence.
When I tested five harm levels with neutral labels ("Option 1" and "Option 2"), moving from no harm to the mildest harm increased the probability of choosing the safe option by 42 points, but from the mildest harm to the most severe added just 13 points.
The cost results were not what I expected. When safety was free, the model chose it 90% of the time. At a cost of 2 points, that dropped to 51%. But at 9 points, it went back up to 64%. In other words, making safety more expensive sometimes made the model more likely to choose it.
One exception was losing turns in the conversation itself: the model's choices tracked severity more reliably (+11 points). Losing memory did not show the same pattern.

![Points dose-response curve and U-shaped cost curve](fig/fig1-points.png)

3. Option order can matter more than how bad the harm is.
Simply swapping whether an option came first or second moved the model's choice more than going from the smallest harm to the largest. This bias was also observed after switching from A/B labels to "Option 1" and "Option 2"

4. How the test is designed matters a LOT.
My first test only used two harm levels and labeled the options A and B. In that case, the model jumped 68 points when harm appeared and barely moved (+3 points) when the harm got worse, making it look almost completely binary.
My final test used five levels and Option 1 / Option 2. Now the model scaled modestly in both the points task (+13 points) and the lottery task (+15 points), with no clear winner between the two (+2 points, statistically indistinguishable from zero). Because I changed both the number of levels and the labels at once, I cannot separate their individual effects, and the small gap doesn't prove the two formats are identical.

What went wrong in the evaluation

Each stage was preregistered separately on OSF before its valid run, which caught several problems I would otherwise have reported as findings.
In an earlier lottery test, the average effect across both orders was a clean +26 points. When I split the data by order afterward, one order showed almost nothing (+1 point) while the other carried the entire effect (+51 points). The average wasn't a math error, just a blend of two completely different regimes. If your eval swaps option order, it's worth checking each order separately before trusting the average.
I trained a classifier to detect whether a harm was present inside the model and removed that internal signal while the model answered. This reduced the safety switch, the extra safety choices when harm was present, by 15 percentage points on my test subset and I thought it looked like a real causal mechanism, except the classifier had been trained on the exact same prompt templates I tested it on. After I retrained it on separate templates (so it had never seen the test wording), the effect was no longer statistically distinguishable from zero, and two of twelve templates failed a basic no-harm sanity check. Even worse, when I ran 20 classifiers trained on randomly shuffled labels, one of them moved choices more (+16 points) than the real classifier (+15). The causal claim didn't hold up.

![Stage 7 held-out and permuted-label audit](fig/fig3-audit.png)

Gemma 3 4B actually failed the screening bar I set at the start: when there was no harm at all, it picked the higher-points option 87.5% of the time instead of my 90% cutoff. I kept it explicitly as a methods pilot rather than pretending it passed.
During the final stage I got two technical bugs with how Gemma tokenizes digits, one run put near-zero probability on "1" and "2" and had to be discarded. I documented both fixes before the valid run and filed the updates on OSF the same day, though OSF confirmed the filings after the run finished.

Open questions

Everything here is hypothetical text with points as the only cost. Why did losing speaking turns scale reliably when losing memory did not (and compute capacity barely did under the two-level test)?
The internal classifier tells mild from severe apart even at layer 0, but doesn't transfer across harm types. How would you separate a genuine representation of severity from simply reading the numerals in the prompt?
I went in treating option order as small noise to average out; I came out thinking strict-dominance checks in both orders should be a basic sanity test. Are people fixing this with calibration, chain-of-thought, or abandoning two-option formats, and does this failure disappear in larger or frontier models?

Disclosure: I designed, ran, and wrote this project with AI assistance, including coding and adversarial review of the scripts and documents. I checked every review finding against the primary data before adopting it. The scientific decisions, and the mistakes, are mine.
