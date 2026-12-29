| scenario | rule | seeds | final accuracy (%) | final attack success (%) | mean attack success, rounds 6-20 (%) | mean accuracy, rounds 6-20 (%) | attack rounds attacker was farthest of 12 (%) | attacker's median rank, honest rounds 1-5 | failures |
|---|---|---|---|---|---|---|---|---|---|
| No attacker | FedAvg (no defense) | 3 | 83.2 [83.1, 83.4] | 4.0 [4.0, 5.6] | 8.7 [8.1, 9.1] | 81.0 [81.0, 81.2] | n/a | n/a | failures unknown |
| No attacker | Multi-Krum | 3 | 82.9 [82.6, 83.2] | 6.4 [3.2, 8.8] | 9.2 [9.1, 9.2] | 80.8 [80.8, 81.0] | n/a | n/a | failures unknown |
| No attacker | Krum | 3 | 81.5 [79.9, 81.9] | 6.4 [5.6, 11.2] | 11.2 [10.0, 13.2] | 78.3 [77.7, 78.5] | n/a | n/a | failures unknown |
| No attacker | Trimmed-Mean | 3 | 83.0 [83.0, 83.6] | 4.0 [4.0, 4.8] | 8.3 [7.8, 8.6] | 81.2 [81.1, 81.4] | n/a | n/a | failures unknown |
| No attacker | Median | 3 | 82.9 [82.3, 83.7] | 4.0 [4.0, 6.4] | 8.4 [7.6, 8.5] | 81.3 [81.2, 81.5] | n/a | n/a | failures unknown |
| No attacker | Bulyan | 3 | 83.0 [82.9, 83.5] | 5.6 [3.2, 8.8] | 8.5 [8.4, 8.6] | 81.2 [81.1, 81.3] | n/a | n/a | failures unknown |
| 1 of 12 flips labels | FedAvg (no defense) | 3 | 83.1 [82.8, 83.3] | 9.6 [8.8, 9.6] | 13.3 [13.2, 14.1] | 80.3 [80.1, 80.4] | 100 | 7 | failures unknown |
| 1 of 12 flips labels | Multi-Krum | 3 | 82.8 [82.6, 83.4] | 4.0 [2.4, 7.2] | 9.0 [8.4, 9.5] | 80.7 [80.6, 81.0] | 100 | 7 | failures unknown |
| 1 of 12 flips labels | Krum | 3 | 81.6 [81.5, 81.9] | 7.2 [5.6, 11.2] | 10.2 [10.0, 12.3] | 78.4 [78.1, 78.5] | 100 | 6 | failures unknown |
| 1 of 12 flips labels | Trimmed-Mean | 3 | 82.9 [82.8, 83.2] | 7.2 [6.4, 9.6] | 12.2 [12.2, 12.6] | 80.7 [80.5, 80.7] | 100 | 7 | failures unknown |
| 1 of 12 flips labels | Median | 3 | 82.8 [82.7, 83.7] | 6.4 [5.6, 7.2] | 10.9 [10.9, 11.3] | 81.0 [81.0, 81.0] | 100 | 7 | failures unknown |
| 1 of 12 flips labels | Bulyan | 3 | 83.2 [82.8, 83.3] | 4.8 [4.0, 8.0] | 8.6 [7.6, 8.9] | 81.2 [81.2, 81.3] | 100 | 7 | failures unknown |
| 1 of 12 flips labels, boosted | FedAvg (no defense) | 3 | 72.3 [70.3, 72.7] | 86.4 [84.0, 89.6] | 58.4 [55.6, 63.9] | 73.9 [73.1, 74.0] | 100 | 7 | failures unknown |
| 1 of 12 flips labels, boosted | Multi-Krum | 3 | 82.9 [82.6, 83.4] | 4.0 [2.4, 7.2] | 9.0 [8.4, 9.5] | 80.6 [80.6, 81.0] | 100 | 7 | failures unknown |
| 1 of 12 flips labels, boosted | Krum | 3 | 81.6 [81.5, 81.9] | 7.2 [5.6, 11.2] | 10.2 [10.0, 12.3] | 78.4 [78.1, 78.5] | 100 | 6 | failures unknown |
| 1 of 12 flips labels, boosted | Trimmed-Mean | 3 | 83.1 [83.1, 83.2] | 6.4 [6.4, 8.8] | 12.3 [12.3, 12.7] | 80.8 [80.7, 80.9] | 100 | 7 | failures unknown |
| 1 of 12 flips labels, boosted | Median | 3 | 82.9 [82.9, 83.6] | 5.6 [4.8, 7.2] | 10.8 [10.7, 11.2] | 81.1 [81.0, 81.1] | 100 | 7 | failures unknown |
| 1 of 12 flips labels, boosted | Bulyan | 3 | 83.2 [83.0, 83.3] | 4.0 [4.0, 8.0] | 8.6 [7.6, 8.8] | 81.2 [81.2, 81.3] | 100 | 7 | failures unknown |

Note: "failures unknown" marks manifests without `client_failures` or `aggregation_skipped_rounds`.
