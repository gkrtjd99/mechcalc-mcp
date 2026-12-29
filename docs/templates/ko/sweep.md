# 볼스크류 경간 한계

엔진 `mechcalc 0.3.2` · formula pack `1.11.0` · 점 9개, 선형 간격

## 1. 범위와 경계

| 변화 입력 | 시작 | 끝 | 점 수 |
|---|---|---|---|
| cs.supportSpanA | 400 mm | 1200 mm | 9 |

| 판정 | 만족 구간 | 경계 | 경계 구간 |
|---|---|---|---|
| cs.criticalSpeed ≥ 3000 rpm | 400 – 777.1744 mm | **777.1744 mm** | [777.17437, 777.17437] |

## 2. 격자

| supportSpanA [mm] | cs.criticalSpeed [rpm] | 판정 |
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

## 3. 확인 필요

- `cs.supportCoefficient` = 15.1 — 가정값: catalog coefficient

## 4. 재현

격자의 각 점은 일반 체인입니다. 어느 점이든 `calculation_report`로 전체 계산서를 만들 수 있습니다.
