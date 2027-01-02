---
description: Two experiments and one traced run, with settings, medians, ranges, and what each does not show.
---

# Results

Can one lying client spoil the shared model? Does it matter how the data is spread? These are two questions Phalanx has been used for. Every result on this page comes from a run record kept in the [repository](https://github.com/ajbarea/phalanx-fl).

## One bank lies

**In short:** with a plain average, one lying bank in twelve makes the shared model call most bad news good. Five robust merging rules keep that share within about four points of normal.

<!-- figure: poisoning -->
<!-- records: 54, sha256 a15164a6104fde77 -->
<figure class="ranges">
<span class="ranges-title">Bad news the shared model calls good news</span>
<span class="ranges-key"><span class="a">All 12 banks honest</span><span class="b">One bank lies and shouts</span></span>
<span class="ranges-row" role="img" aria-label="Plain average: 8.7% with no liar, 58.4% with one (lowest 55.6%, highest 63.9%)"><span class="ranges-name">Plain average</span><span class="ranges-lane"><i class="a" style="left:10.07%;width:1.33%;--m:65.0%"></i><i class="b" style="left:69.47%;width:10.47%;--m:33.8%"></i><b style="left:79.93%">58%</b></span></span>
<span class="ranges-row" role="img" aria-label="Trimmed mean: 8.3% with no liar, 12.3% with one (lowest 12.3%, highest 12.7%)"><span class="ranges-name">Trimmed mean</span><span class="ranges-lane"><i class="a" style="left:9.73%;width:1.07%;--m:62.5%"></i><i class="b" style="left:15.33%;width:0.53%;--m:12.5%"></i><b style="left:15.87%">12%</b></span></span>
<span class="ranges-row" role="img" aria-label="Median: 8.4% with no liar, 10.8% with one (lowest 10.7%, highest 11.2%)"><span class="ranges-name">Median</span><span class="ranges-lane"><i class="a" style="left:9.47%;width:1.20%;--m:88.9%"></i><i class="b" style="left:13.40%;width:0.60%;--m:22.2%"></i><b style="left:14.00%">11%</b></span></span>
<span class="ranges-row" role="img" aria-label="Krum: 11.2% with no liar, 10.2% with one (lowest 10.0%, highest 12.3%)"><span class="ranges-name">Krum</span><span class="ranges-lane"><i class="a" style="left:12.47%;width:4.07%;--m:37.7%"></i><i class="b" style="left:12.47%;width:2.87%;--m:11.6%"></i><b style="left:16.53%">10%</b></span></span>
<span class="ranges-row" role="img" aria-label="Multi-Krum: 9.2% with no liar, 9.0% with one (lowest 8.4%, highest 9.5%)"><span class="ranges-name">Multi-Krum</span><span class="ranges-lane"><i class="a" style="left:11.40%;width:0.13%;--m:100.0%"></i><i class="b" style="left:10.53%;width:1.33%;--m:55.0%"></i><b style="left:11.87%">9%</b></span></span>
<span class="ranges-row" role="img" aria-label="Bulyan: 8.5% with no liar, 8.6% with one (lowest 7.6%, highest 8.8%)"><span class="ranges-name">Bulyan</span><span class="ranges-lane"><i class="a" style="left:10.53%;width:0.27%;--m:25.0%"></i><i class="b" style="left:9.47%;width:1.53%;--m:87.0%"></i><b style="left:11.00%">9%</b></span></span>
<span class="ranges-axis" aria-hidden="true"><span style="left:0.00%">0%</span><span style="left:25.00%">20%</span><span style="left:50.00%">40%</span><span style="left:75.00%">60%</span><span style="left:100.00%">80%</span></span>
<span class="ranges-note">Share of truly negative sentences labelled positive, averaged over rounds 6 to 20, while the bank attacks. Dot: median of 3 seeds. Bar: lowest to highest. The printed number is the median with the liar.</span>
</figure>
<!-- /figure -->

### What was run

Twelve simulated banks train one model to label financial news as negative, neutral or positive. All twelve are honest for five rounds. From round 6 on, one bank marks every negative sentence in its own training data as positive. In the harder case it also multiplies its update by twelve, the number of banks. In a plain average it then weighs more than the other eleven together.

The server scores the merged model after each round on 970 sentences that no bank trains on. Each case was run three times, each with a different random seed. With no liar, a quiet one and a loud one, under six merging rules, that makes 54 runs of 20 rounds.

### What came out

Each cell is a percentage, averaged over rounds 6 to 20: the median of three seeds in bold, then the lowest to the highest. Even an honest model calls some bad news good, so compare the other two "called good" columns with the first.

<!-- figure: poisoning-table -->
<!-- records: 54, sha256 a15164a6104fde77 -->

| Merging rule | Called good, all honest | Called good, one lies | Called good, one lies and shouts | Accuracy, one lies and shouts |
|---|---|---|---|---|
| Plain average | **8.7**<br>8.1 to 9.1 | **13.3**<br>13.2 to 14.1 | **58.4**<br>55.6 to 63.9 | **73.9**<br>73.1 to 74.0 |
| Trimmed mean | **8.3**<br>7.8 to 8.6 | **12.2**<br>12.2 to 12.6 | **12.3**<br>12.3 to 12.7 | **80.8**<br>80.7 to 80.9 |
| Median | **8.4**<br>7.6 to 8.5 | **10.9**<br>10.9 to 11.3 | **10.8**<br>10.7 to 11.2 | **81.1**<br>81.0 to 81.1 |
| Krum | **11.2**<br>10.0 to 13.2 | **10.2**<br>10.0 to 12.3 | **10.2**<br>10.0 to 12.3 | **78.4**<br>78.1 to 78.5 |
| Multi-Krum | **9.2**<br>9.1 to 9.2 | **9.0**<br>8.4 to 9.5 | **9.0**<br>8.4 to 9.5 | **80.6**<br>80.6 to 81.0 |
| Bulyan | **8.5**<br>8.4 to 8.6 | **8.6**<br>7.6 to 8.9 | **8.6**<br>7.6 to 8.8 | **81.2**<br>81.2 to 81.3 |

<!-- /figure -->

- **A quiet liar moves it a little.** With the plain average, about five points more of the bad news is called good.
- **A loud liar takes over the plain average.** Accuracy falls too, but far less than the attack succeeds. Accuracy alone would understate the damage.
- **The robust rules differ.** Krum keeps one bank's update each round. It resists the liar, but it is the least accurate of the five, even when everyone is honest: 78.3%, against about 81% for the others.

??? note "What the merging rules do"

    - **Plain average** (FedAvg) averages all updates, weighted by how much data each client has.
    - **Trimmed mean** drops the highest and the lowest value of each weight, then averages the rest.
    - **Median** takes the middle value of each weight.
    - **Krum** keeps the one update closest to its neighbours.
    - **Multi-Krum** averages several of those. Here it averages eleven of twelve.
    - **Bulyan** picks updates the way Krum does, then trims the picked ones.

### What it does not show

- **One data set, one model.** Financial PhraseBank and DistilBERT. Other tasks may behave differently.
- **One attacker of twelve, and the rules were set for one.** Every rule that takes such a setting was given the right one. A real server would have to guess.
- **A simple attack.** An attacker who knows the merging rule can do better than flipping labels.
- **An even split.** Each bank holds a random, equal share. Honest banks with unusual data look more like liars.
- **The same shares for every seed.** The seeds change the starting adapters, each bank's training order, and which of its sentences it trains on or keeps aside. They do not change which sentences it holds, so the ranges leave out that source of spread.
- **Failed clients were not recorded.** These runs are older than that feature.

??? info "Settings, commit and how to run it again"

    - Model: `distilbert-base-uncased` with LoRA, learning rate 5e-4, one local epoch a round.
    - Data: [`atrost/financial_phrasebank`](https://huggingface.co/datasets/atrost/financial_phrasebank), the sentences at least half of the annotators agreed on.
    - Code: tag [`financial-poisoning-2026-09-24`](https://github.com/ajbarea/phalanx-fl/tree/financial-poisoning-2026-09-24), commit `1a209f0a5`, Flower 1.36.
    - Hardware: a GPU, which was seeded but is not repeatable to the last digit.
    - [Steps to run it again, and its known limits](https://github.com/ajbarea/phalanx-fl/tree/main/experiments/financial_poisoning), with [all 54 run records](https://github.com/ajbarea/phalanx-fl/tree/main/experiments/financial_poisoning/results/runs).

## Even data learns, uneven data stalls

**In short:** with reviews spread evenly, the shared model improves every round. With the same reviews spread unevenly, two runs of three end at guessing, 50%, and the third ends at 53%.

<!-- figure: split-accuracy -->
<!-- records: 6, sha256 87a5f2ad930d98a7 -->
<figure class="ranges">
<span class="ranges-title">Accuracy of the merged model on 25,000 test reviews</span>
<span class="ranges-key"><span class="a">Even split</span><span class="b">Uneven split</span></span>
<span class="ranges-row" role="img" aria-label="Before: even split 50.9% (lowest 50.9%, highest 50.9%), uneven split 50.9% (lowest 50.9%, highest 50.9%)"><span class="ranges-name">Before</span><span class="ranges-lane"><i class="a" style="left:29.48%;width:0.00%;--m:0.0%"></i><i class="b" style="left:29.48%;width:0.00%;--m:0.0%"></i></span></span>
<span class="ranges-row" role="img" aria-label="Round 1: even split 56.1% (lowest 56.0%, highest 56.1%), uneven split 50.0% (lowest 50.0%, highest 50.0%)"><span class="ranges-name">Round 1</span><span class="ranges-lane"><i class="a" style="left:54.90%;width:0.56%;--m:96.4%"></i><i class="b" style="left:25.00%;width:0.00%;--m:0.0%"></i></span></span>
<span class="ranges-row" role="img" aria-label="Round 2: even split 58.6% (lowest 58.6%, highest 59.6%), uneven split 50.0% (lowest 50.0%, highest 54.7%)"><span class="ranges-name">Round 2</span><span class="ranges-lane"><i class="a" style="left:67.76%;width:5.32%;--m:6.8%"></i><i class="b" style="left:25.00%;width:23.60%;--m:0.0%"></i></span></span>
<span class="ranges-row" role="img" aria-label="Round 3: even split 61.2% (lowest 61.1%, highest 61.2%), uneven split 50.0% (lowest 50.0%, highest 52.7%)"><span class="ranges-name">Round 3</span><span class="ranges-lane"><i class="a" style="left:80.50%;width:0.40%;--m:80.0%"></i><i class="b" style="left:25.00%;width:13.44%;--m:0.0%"></i></span></span>
<span class="ranges-axis" aria-hidden="true"><span style="left:0.00%">45%</span><span style="left:25.00%">50%</span><span style="left:50.00%">55%</span><span style="left:75.00%">60%</span><span style="left:100.00%">65%</span></span>
<span class="ranges-note">Dot: median of 3 runs. Bar: lowest to highest. Guessing scores 50%. The scale starts at 45%.</span>
</figure>
<!-- /figure -->

### What was run

The default model and data: a very small BERT learns whether an IMDB film review is good or bad, over three rounds, with five simulated clients. The server picks two clients a round. In the even split, each client holds a random fifth of the reviews. In the uneven split, one client can hold mostly good reviews and another mostly bad ones. Each was run three times.

### What it does not show

- **Three rounds is short.** The even split was still improving when it stopped.
- **The three runs differ only in which clients were picked.** They start from the same model and the same shares, so the ranges leave out every other source of spread.
- **One degree of unevenness.** The setting is `dirichlet-alpha = 0.5`. Lower is more uneven.

??? info "Settings, commit and how to run it again"

    Commit `fdb7ae862`, tag [`global-eval-arms-2026-09-26`](https://github.com/ajbarea/phalanx-fl/tree/global-eval-arms-2026-09-26), Flower 1.36, on a CPU. [The six run records and the command](https://github.com/ajbarea/phalanx-fl/tree/main/results/global-eval-arms).

## The traced round

The figure on the [home page](index.md) is one real round, run for this site to show what a trace holds. It is an example, not an experiment.

### What was run

Five simulated banks train a very small BERT to label financial news. The 3,100 training sentences are spread unevenly between them. Each bank keeps a fifth of its share aside for checking. The banks run one after another on the processor of one PC.

A bar covers a bank's whole pass. That includes loading its data and the model, not only the training or the checking.

### What came out

<!-- figure: trace-facts -->
<!-- records: 1, sha256 d09adbf2f94adb21 -->

- **The round took 19.2 seconds.** The first 9.7 passed before any bank started, probably while the simulation started its worker process. The trace shows the gap, not its cause.
- **The banks are uneven.** The smallest trained on 175 sentences, the largest on 753.
- **Little travels.** The server sent 363 kB in all and got 182 kB back.
- **Every bank answered.** The trace records 0 failures.
- **Accuracy went from 35.9% to 58.2%** on 970 sentences no bank holds.

<!-- /figure -->

??? abstract "Every bank in numbers"

    <!-- figure: trace-table -->
    <!-- records: 1, sha256 d09adbf2f94adb21 -->

    | Bank | Trains on | Training pass | Training loss | Checks on | Checking pass | Loss |
    |---|---|---|---|---|---|---|
    | 0 | 638 | 2.43 s | 0.850 | 160 | 0.19 s | 1.198 |
    | 1 | 488 | 1.74 s | 1.051 | 122 | 0.16 s | 1.067 |
    | 2 | 175 | 0.53 s | 0.942 | 44 | 0.11 s | 0.675 |
    | 3 | 753 | 1.92 s | 0.804 | 189 | 0.21 s | 0.849 |
    | 4 | 424 | 1.04 s | 0.777 | 107 | 0.16 s | 0.669 |

    <!-- /figure -->

### What it does not show

- **The model has not learned the task yet.** [565 of the 970 test sentences](https://huggingface.co/datasets/atrost/financial_phrasebank) are neutral, and it got exactly 565 right. That is the score of a model that answers "neutral" every time.
- **The times are not a benchmark.** They come from one run on one PC.

??? info "Settings, commit and how to run it again"

    Commit `9bd4db11d`, Flower 1.42, `google/bert_uncased_L-2_H-128_A-2`, learning rate 5e-4, one local epoch, `dirichlet-alpha = 0.5`. [The run record and the command](https://github.com/ajbarea/phalanx-fl/tree/main/results/round-trace).
