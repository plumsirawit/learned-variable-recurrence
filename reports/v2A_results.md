# Phase v2-A results (dev splits, macro EM over difficulty; auto-generated)

## T1

| model | arm | seed | dev IID | dev OOD | dev far | OOD by difficulty |
|---|---|---|---|---|---|---|
| I | ans | 17 | 0.606 | 0.321 | 0.274 | {'5': 0.24, '6': 0.39, '7': 0.274, '8': 0.38} |
| I | trace | 17 | 1.000 | 0.899 | 0.318 | {'5': 1.0, '6': 0.97, '7': 0.832, '8': 0.796} |
| U | ans | 17 | 0.491 | 0.293 | 0.317 | {'5': 0.25, '6': 0.32, '7': 0.216, '8': 0.388} |
| U | trace | 17 | 0.670 | 0.278 | 0.323 | {'5': 0.188, '6': 0.302, '7': 0.208, '8': 0.416} |

## T2

| model | arm | seed | dev IID | dev OOD | dev far | OOD by difficulty |
|---|---|---|---|---|---|---|
| I | ans | 17 | 1.000 | 0.043 |  | {'5': 0.082, '6': 0.086, '7': 0.0, '8': 0.004} |
| I | trace | 17 | 1.000 | 0.110 |  | {'5': 0.342, '6': 0.092, '7': 0.006, '8': 0.0} |
| U | ans | 17 | 1.000 | 0.043 |  | {'5': 0.074, '6': 0.088, '7': 0.002, '8': 0.01} |
| U | trace | 17 | 1.000 | 0.010 |  | {'5': 0.0, '6': 0.04, '7': 0.0, '8': 0.0} |

## T3

| model | arm | seed | dev IID | dev OOD | dev far | OOD by difficulty |
|---|---|---|---|---|---|---|
| I | ans | 17 | 0.653 | 0.173 |  | {'3': 0.1735} |
| U | ans | 17 | 0.661 | 0.191 |  | {'3': 0.191} |

## T4

| model | arm | seed | dev IID | dev OOD | dev far | OOD by difficulty |
|---|---|---|---|---|---|---|
| I | ans | 17 | 0.246 | 0.252 |  | {'5': 0.232, '6': 0.282, '7': 0.238, '8': 0.254} |
| I | trace | 17 | 0.342 | 0.251 |  | {'5': 0.234, '6': 0.252, '7': 0.266, '8': 0.252} |
| U | ans | 17 | 0.255 | 0.246 |  | {'5': 0.262, '6': 0.262, '7': 0.242, '8': 0.22} |
| U | trace | 17 | 0.272 | 0.247 |  | {'5': 0.236, '6': 0.256, '7': 0.252, '8': 0.244} |

## Preregistered hypotheses (per seed; paired stratified bootstrap, 95% CI)

- H2a T1 s17: I-trace − U-ans OOD = +0.606 [+0.583, +0.628] → PASS
- H2a T1 s17: I-trace − I-ans OOD = +0.579 [+0.555, +0.602] → PASS
- H2a T4 s17: I-trace − U-ans OOD = +0.005 [-0.022, +0.029] → fail
- H2a T4 s17: I-trace − I-ans OOD = -0.001 [-0.026, +0.024] → fail
- H2b T1 s17: I-ans − U-ans OOD = +0.028 [+0.007, +0.048] → within 5 pts
- H2b T2 s17: I-ans − U-ans OOD = -0.001 [-0.010, +0.009] → within 5 pts
- H2b T4 s17: I-ans − U-ans OOD = +0.005 [-0.015, +0.024] → within 5 pts
- H2c T2 s17: I-trace OOD = 0.110 → < 20% (as predicted)

### Summary (seeds passing / available)

- ('H2a', 1, ('I', 'ans')): 1/1
- ('H2a', 1, ('U', 'ans')): 1/1
- ('H2a', 4, ('I', 'ans')): 0/1
- ('H2a', 4, ('U', 'ans')): 0/1
- ('H2b', 1): 1/1
- ('H2b', 2): 1/1
- ('H2b', 4): 1/1
- ('H2c',): 1/1
