# Phase v2-A results (dev splits, macro EM over difficulty; auto-generated)

## T1

| model | arm | seed | dev IID | dev OOD | dev far | OOD by difficulty |
|---|---|---|---|---|---|---|
| I | ans | 17 | 0.606 | 0.321 | 0.274 | {'5': 0.24, '6': 0.39, '7': 0.274, '8': 0.38} |
| U | ans | 17 | 0.491 | 0.293 | 0.317 | {'5': 0.25, '6': 0.32, '7': 0.216, '8': 0.388} |
| U | trace | 17 | 0.670 | 0.278 | 0.323 | {'5': 0.188, '6': 0.302, '7': 0.208, '8': 0.416} |

## T4

| model | arm | seed | dev IID | dev OOD | dev far | OOD by difficulty |
|---|---|---|---|---|---|---|
| U | trace | 17 | 0.272 | 0.247 |  | {'5': 0.236, '6': 0.256, '7': 0.252, '8': 0.244} |

## Preregistered hypotheses (per seed; paired stratified bootstrap, 95% CI)

- H2b T1 s17: I-ans − U-ans OOD = +0.028 [+0.007, +0.048] → within 5 pts

### Summary (seeds passing / available)

- ('H2b', 1): 1/1
