---
description: Every setting of a Phalanx run, with its default, and how to change one for a single run.
---

# Settings

Pass a setting for one run with `--run-config`. Nothing in the repository has to change.

```bash
uv run flwr run . local --run-config 'num-server-rounds=5 partitioner="iid"' #(1)!
```

1.  Text values need double quotes inside the single ones. Numbers do not.

## Model and data

| Setting | Default | Meaning |
|---|---|---|
| `model-name` | `google/bert_uncased_L-2_H-128_A-2` | Any Hugging Face text classifier backbone. |
| `lora-target-modules` | `""` | Layers that get an adapter, comma-separated. DistilBERT needs `q_lin,v_lin`. Empty uses PEFT's choice for the model. |
| `dataset` | `stanfordnlp/imdb` | A Hugging Face dataset with `train` and `test` splits. |
| `text-column` | `text` | The column that holds the text. |
| `num-labels` | `2` | Number of classes. |
| `partitioner` | `dirichlet` | `dirichlet` spreads the data unevenly, `iid` evenly. |
| `dirichlet-alpha` | `0.5` | Lower is more uneven. |

## Training

| Setting | Default | Meaning |
|---|---|---|
| `num-server-rounds` | `3` | Rounds. |
| `local-epochs` | `1` | Passes each client makes over its data per round. |
| `learning-rate` | `5e-5` | Learning rate on each client. |
| `fraction-train` | `0.1` | Share of clients picked to train. Flower picks at least two. |
| `fraction-evaluate` | `0.1` | Share of clients picked to check. At least two. |
| `global-eval-size` | `0` | Test rows the server scores each round. `0` means all of them, which is slow on a CPU. |
| `seed` | `0` | Shifts the data split, the starting adapters and each client's training order. |

!!! note "Two runs with one seed can still differ"

    When only some clients are picked, Flower picks them from node ids that are new in every run. Set both fractions to `1.0` to use every client every round.

## Merging rules

| Setting | Default | Meaning |
|---|---|---|
| `strategy` | `fedavg` | `fedavg`, `krum`, `multikrum`, `trimmed-mean`, `median` or `bulyan`. |
| `num-malicious` | `0` | Attackers that Krum, Multi-Krum and Bulyan should expect. |
| `num-nodes-to-select` | `1` | How many updates Multi-Krum averages. |
| `trim-beta` | `0.2` | Share that the trimmed mean cuts from each end. |

[Results](results.md#one-bank-lies) shows how these rules did against one attacker.

## Attackers

| Setting | Default | Meaning |
|---|---|---|
| `malicious-partitions` | `""` | Which clients attack, comma-separated, such as `0` or `0,3`. |
| `attack` | `none` | `none` or `label-flip`. |
| `flip-from` | `0` | The class an attacker relabels. |
| `flip-to` | `1` | The class it relabels to. |
| `boost` | `1.0` | The attacker multiplies its update by this. |
| `attack-start-round` | `1` | First round of the attack. |

Every run reports how often the merged model mistakes `flip-from` for `flip-to`, attacked or not. It is in the run record as `attack_success_rate`.

## Simulation

The number of clients and the processor share of each are set with `--federation-config`:

```bash
uv run flwr run . local --federation-config 'num-supernodes=10 client-resources-num-cpus=2'
```

| Setting | Used by `make run` | Meaning |
|---|---|---|
| `num-supernodes` | `5` | Simulated clients. |
| `client-resources-num-cpus` | `2` | CPUs reserved per client. Six CPUs then run three clients at a time. |
| `client-resources-num-gpus` | `0.0` | Share of a GPU per client. |

`otel-service-name` (default `phalanx-fl`) is the service name in the traces.
