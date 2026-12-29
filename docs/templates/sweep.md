# Ball screw span limit

Engine `mechcalc 0.3.2` · formula pack `1.11.0` · 9 points, linear

## 1. Range and boundaries

| varied | from | to | points |
|---|---|---|---|
| cs.supportSpanA | 400 mm | 1200 mm | 9 |

| check | holds | boundary | bracket |
|---|---|---|---|
| cs.criticalSpeed ≥ 3000 rpm | 400 – 777.1744 mm | **777.1744 mm** | [777.17437, 777.17437] |

## 2. Grid

| supportSpanA [mm] | cs.criticalSpeed [rpm] | check |
|---|---|---|
| 400 | 11325 | PASS |
| 500 | 7248 | PASS |
| 600 | 5033 | PASS |
| 700 | 3698 | PASS |
| 800 | 2831 | FAIL |
| 900 | 2237 | FAIL |
| 1000 | 1812 | FAIL |
| 1100 | 1498 | FAIL |
| 1200 | 1258 | FAIL |

## 3. To confirm

- `cs.supportCoefficient` = 15.1 — assumed: catalog coefficient

## 4. Reproduce

Each grid point is an ordinary chain; `calculation_report` on any one gives its full sheet.
