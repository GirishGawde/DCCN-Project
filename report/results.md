# Simulation Results Matrix

Benchmark across 6 network conditions (3 buses, 120 ticks, seed 42, 5 s/tick).

## Run 1: Loss 0%, Outage Off (Run #20)

| Strategy | avgAgeS | maxAgeS | errorM | deliveryPct | overhead |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **none** | 51.36 s | 310.00 s | 513.61 m | 68% | 0.75x |
| **inorder** | 50.00 s | 310.00 s | 500.00 m | 53% | 0.82x |
| **selective** | 47.58 s | 310.00 s | 475.83 m | 59% | 0.76x |

- **Lowest avgAgeS:** `selective` (47.58 s)
- **Highest deliveryPct:** `none` (68%)
- **Lowest overhead:** `none` (0.75x)

## Run 2: Loss 0%, Outage On (ticks 40-60) (Run #21)

| Strategy | avgAgeS | maxAgeS | errorM | deliveryPct | overhead |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **none** | 68.51 s | 325.00 s | 685.14 m | 63% | 0.75x |
| **inorder** | 128.10 s | 355.00 s | 1280.97 m | 34% | 0.82x |
| **selective** | 56.34 s | 325.00 s | 563.47 m | 50% | 0.84x |

- **Lowest avgAgeS:** `selective` (56.34 s)
- **Highest deliveryPct:** `none` (63%)
- **Lowest overhead:** `none` (0.75x)

## Run 3: Loss 10%, Outage Off (Run #22)

| Strategy | avgAgeS | maxAgeS | errorM | deliveryPct | overhead |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **none** | 52.28 s | 310.00 s | 522.78 m | 67% | 0.75x |
| **inorder** | 56.03 s | 310.00 s | 560.28 m | 43% | 0.82x |
| **selective** | 47.97 s | 310.00 s | 479.72 m | 57% | 0.79x |

- **Lowest avgAgeS:** `selective` (47.97 s)
- **Highest deliveryPct:** `none` (67%)
- **Lowest overhead:** `none` (0.75x)

## Run 4: Loss 10%, Outage On (ticks 40-60) (Run #23)

| Strategy | avgAgeS | maxAgeS | errorM | deliveryPct | overhead |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **none** | 65.65 s | 325.00 s | 656.53 m | 60% | 0.75x |
| **inorder** | 135.18 s | 365.00 s | 1351.81 m | 30% | 0.82x |
| **selective** | 56.55 s | 325.00 s | 565.56 m | 50% | 0.83x |

- **Lowest avgAgeS:** `selective` (56.55 s)
- **Highest deliveryPct:** `none` (60%)
- **Lowest overhead:** `none` (0.75x)

## Run 5: Loss 30%, Outage Off (Run #24)

| Strategy | avgAgeS | maxAgeS | errorM | deliveryPct | overhead |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **none** | 66.08 s | 335.00 s | 660.83 m | 58% | 0.75x |
| **inorder** | 159.75 s | 355.00 s | 1597.50 m | 16% | 0.82x |
| **selective** | 52.31 s | 325.00 s | 523.06 m | 46% | 0.85x |

- **Lowest avgAgeS:** `selective` (52.31 s)
- **Highest deliveryPct:** `none` (58%)
- **Lowest overhead:** `none` (0.75x)

## Run 6: Loss 30%, Outage On (ticks 40-60) (Run #25)

| Strategy | avgAgeS | maxAgeS | errorM | deliveryPct | overhead |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **none** | 65.75 s | 345.00 s | 657.50 m | 49% | 0.75x |
| **inorder** | 189.23 s | 415.00 s | 1892.22 m | 14% | 0.82x |
| **selective** | 58.20 s | 325.00 s | 581.94 m | 41% | 0.83x |

- **Lowest avgAgeS:** `selective` (58.20 s)
- **Highest deliveryPct:** `none` (49%)
- **Lowest overhead:** `none` (0.75x)

## Overall Comparative Summary

| Run | Loss | Outage | Lowest avgAgeS | Highest deliveryPct | Lowest overhead |
| :---: | :---: | :---: | :---: | :---: | :---: |
| #20 | 0% | No | `selective` (47.58s) | `none` (68%) | `none` (0.75x) |
| #21 | 0% | Yes (40-60) | `selective` (56.34s) | `none` (63%) | `none` (0.75x) |
| #22 | 10% | No | `selective` (47.97s) | `none` (67%) | `none` (0.75x) |
| #23 | 10% | Yes (40-60) | `selective` (56.55s) | `none` (60%) | `none` (0.75x) |
| #24 | 30% | No | `selective` (52.31s) | `none` (58%) | `none` (0.75x) |
| #25 | 30% | Yes (40-60) | `selective` (58.2s) | `none` (49%) | `none` (0.75x) |

