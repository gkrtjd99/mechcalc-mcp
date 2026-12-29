# 스프링

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../spring.md)

- [압축 코일 스프링 좌굴 (임계 처짐·안정 자유 길이)](#springcompression-bucklingv1)
- [압축 코일 스프링 피로 안전율 (Zimmerli)](#springcompression-fatiguev1)
- [원통 코일 압축 스프링 상수](#springcompression-ratev1)
- [압축 코일 스프링 정하중 설계 (응력·밀착 길이·안전율)](#springcompression-static-designv1)
- [접시 스프링 하중·응력·적층·피로 수명](#springdisc-springv1)
- [인장 코일 스프링 설계 (초기 장력·훅 응력)](#springextension-designv1)
- [코일 스프링 서징 고유진동수](#springsurge-frequencyv1)
- [비틀림 코일 스프링 설계 (굽힘 응력·각 강성)](#springtorsion-designv1)
- [스프링 강선 인장강도와 허용응력](#springwire-strengthv1)

<a id="springcompression-bucklingv1"></a>
### 압축 코일 스프링 좌굴 (임계 처짐·안정 자유 길이) (Helical compression spring buckling (critical deflection, stable free length))

`spring.compression-buckling.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

원통 코일 압축 스프링의 좌굴 확인으로, 선택한 단말 지지 조건에서 좌굴이 일어나는 처짐과 전혀 좌굴하지 않는 자유 길이의 한계를 구합니다.

```math
\lambda_{\mathrm{eff}}=\frac{\alpha L_0}{D},\quad y_{cr}=L_0C_1'\left[1-\sqrt{1-\frac{C_2'}{\lambda_{\mathrm{eff}}^2}}\right],\quad C_1'=\frac{E}{2(E-G)},\quad C_2'=\frac{2\pi^2(E-G)}{2G+E},\quad L_0<\frac{\pi D}{\alpha}\sqrt{\frac{2(E-G)}{2G+E}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `freeLength` | 길이 | m | 필수 |  |
| `meanCoilDiameter` | 길이 | m | 필수 |  |
| `elasticModulus` | 응력 | Pa | 필수 |  |
| `shearModulus` | 응력 | Pa | 필수 |  |
| `endSupport` | 텍스트 | – | 필수 | `flat-parallel-plates`, `flat-plate-and-pivot`, `both-pivoted`, `clamped-free` |
| `workingDeflection` | 길이 | m | 선택; 기본값 0 m |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `endConditionConstant` | 비율 | – |
| `effectiveSlenderness` | 비율 | – |
| `stableFreeLengthLimit` | 길이 | m |
| `criticalDeflection` | 길이 | m |
| `deflectionMargin` | 비율 | – |
| `absolutelyStable` | 텍스트 | – |

**가정**

- 단말 지지 상수는 Shigley 표 10-2를 따릅니다: flat-parallel-plates 0.5(연삭한 클로즈드 엔드를 평행한 평판 사이에 지지), flat-plate-and-pivot 0.707, both-pivoted 1, clamped-free 2.
- C2'/λ²가 1 이상이면 스프링은 절대 안정이고 criticalDeflection은 무한대입니다. 강의 자유 길이 한계는 약 2.63·D/α입니다.
- deflectionMargin은 임계 처짐을 workingDeflection(기본값 0이면 무한대)과 비교합니다. 1보다 충분히 크게 두거나, 스프링을 봉이나 구멍으로 안내하십시오.

**적용 조건**

- 표에 나온 단말 지지 조건의 원형 단면 선 원통 코일 압축 스프링

**한계**

- 단말 조건 상수는 단말을 얼마나 잘 연삭하고 앉혔는지에 따라 달라집니다
- 안내봉이나 안내관은 거동을 바꾸며 모델에 포함하지 않습니다

**근거**

- 유효 세장비 αL0/D와 탄성 상수 C1', C2'로 임계 처짐을 구하고, C2'/λ²가 1을 넘으면 절대 안정이며 이를 자유 길이 한계로 나타냅니다. 손계산과, 출처 예제 10-1의 강에 대한 자유 길이 한계로 확인했습니다.
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 12쪽, 식 10-10과 10-11
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 13쪽, 표 10-2
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 14쪽, 식 10-12와 10-13
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 26쪽, 예제 10-1 (g)
- 기준 테스트: `test_buckling_limits_and_critical_deflection`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "spring.compression-buckling.v1",
  "inputs": {
    "freeLength": "? mm",
    "meanCoilDiameter": "? mm",
    "elasticModulus": "? MPa",
    "shearModulus": "? MPa",
    "endSupport": "flat-parallel-plates | flat-plate-and-pivot | both-pivoted | clamped-free",
    "workingDeflection": "0 m  (optional; default 0 m)"
  }
}
```

</details>

<a id="springcompression-fatiguev1"></a>
### 압축 코일 스프링 피로 안전율 (Zimmerli) (Helical compression spring fatigue safety factor (Zimmerli data))

`spring.compression-fatigue.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

두 하중 사이를 반복하는 강제 원통 코일 압축 스프링의 무한 수명 피로 안전율을, 쇼트피닝하지 않은 선과 쇼트피닝한 선에 대한 Zimmerli 내구 데이터와 Gerber, Goodman 또는 Sines 기준으로 계산합니다.

```math
\tau_{a,m}=K_B\frac{8F_{a,m}D}{\pi d^3},\quad S_{su}=0.67S_{ut},\quad \text{Gerber: }S_{se}=\frac{S_{sa}'}{1-(S_{sm}'/S_{su})^2},\ S_{sa}=\frac{r^2S_{su}^2}{2S_{se}}\left[-1+\sqrt{1+\left(\frac{2S_{se}}{rS_{su}}\right)^2}\right],\quad n_f=\frac{S_{sa}}{\tau_a}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `wireDiameter` | 길이 | m | 필수 |  |
| `meanCoilDiameter` | 길이 | m | 필수 |  |
| `maximumForce` | 힘 | N | 필수 |  |
| `minimumForce` | 힘 | N | 필수 |  |
| `tensileStrength` | 응력 | Pa | 선택 |  |
| `surface` | 텍스트 | – | 필수 | `unpeened`, `peened` |
| `criterion` | 텍스트 | – | 필수 | `gerber`, `goodman`, `sines` |
| `springCount` | 개수 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `bergstrasserFactor` | 비율 | – |
| `alternatingStress` | 응력 | Pa |
| `meanStress` | 응력 | Pa |
| `torsionalUltimateStrength` | 응력 | Pa |
| `enduranceIntercept` | 응력 | Pa |
| `alternatingStrength` | 응력 | Pa |
| `fatigueSafetyFactor` | 비율 | – |
| `maximumStress` | 응력 | Pa |
| `maximumForcePerSpring` | 힘 | N |
| `minimumForcePerSpring` | 힘 | N |

**가정**

- Zimmerli 내구 성분: 쇼트피닝하지 않은 선은 Ssa' = 35 kpsi(241 MPa), Ssm' = 55 kpsi(379 MPa), 쇼트피닝한 선은 57.5 kpsi(398 MPa), 77.5 kpsi(534 MPa)입니다. 강도와 관계없이 지름 10 mm 미만의 강제 스프링 선에 적용되며, 그보다 굵은 선은 거부합니다.
- tensileStrength는 선재의 Sut이며, 예를 들어 spring.wire-strength.v1에서 얻습니다. Ssu = 0.67·Sut입니다.
- 하중선은 원점을 지나는 직선(r = τa/τm 일정)입니다. Goodman: Sse = Ssa'/(1 − Ssm'/Ssu), Ssa = r·Sse·Ssu/(r·Ssu + Sse). Sines는 평균 응력을 무시하고 Ssa = Ssa'를 씁니다.
- 정하중 조건과 밀착 시 응력은 spring.compression-static-design.v1로 확인하십시오. maximumStress는 maximumForce에서의 응력입니다.
- springCount는 같은 스프링 여러 개를 나란히(병렬로) 두고 하중을 똑같이 나눌 때 쓰는 선택 입력입니다. 이때 maximumForce와 minimumForce는 전체 하중이고, 스프링 하나가 그 1/n(maximumForcePerSpring, minimumForcePerSpring)을 받으며, 응력과 안전율은 스프링 하나 기준입니다.
- 응력만 필요하면 tensileStrength는 선택 입력입니다. 없으면 교번·평균·최대 응력을 계산하고, Sut가 필요한 torsionalUltimateStrength, enduranceIntercept, alternatingStrength, fatigueSafetyFactor는 빠집니다.

**적용 조건**

- 선 지름 10 mm 미만의 강제 원통 코일 압축 스프링
- 하중비가 일정한 무한 수명

**한계**

- Zimmerli 데이터는 비철 선재나 지름 10 mm 이상의 선재에는 적용되지 않습니다
- 서징, 좌굴, 온도 영향은 포함하지 않습니다

**근거**

- Bergsträsser 계수를 적용한 교번·평균 전단 응력, 쇼트피닝하지 않은 또는 쇼트피닝한 스프링강의 Zimmerli 내구 성분, Ssu = 0.67·Sut, 그리고 원점을 지나는 하중선 위에서의 Gerber, Goodman 또는 Sines 기준입니다. 출처 예제의 세 안전율을 모두 재현합니다.
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 51쪽, 식 10-28과 10-29
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 54쪽, 식 10-30
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 55쪽, 식 10-31~10-33
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 56~61쪽, 예제 10-4 (a)~(c)
- 기준 테스트: `test_spring_fatigue_stresses_without_strength`, `test_spring_fatigue_with_strength`, `test_compression_fatigue_shigley_example_10_4`, `test_parallel_springs_in_rate_fatigue_extension_and_wahl`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "spring.compression-fatigue.v1",
  "inputs": {
    "wireDiameter": "? mm",
    "meanCoilDiameter": "? mm",
    "maximumForce": "? N",
    "minimumForce": "? N",
    "tensileStrength": "? MPa  (optional)",
    "surface": "unpeened | peened",
    "criterion": "gerber | goodman | sines",
    "springCount": "?  (optional)"
  }
}
```

</details>

<a id="springcompression-ratev1"></a>
### 원통 코일 압축 스프링 상수 (Cylindrical helical compression spring rate)

`spring.compression-rate.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
k=\frac{Gd^4}{8D^3N_a}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `shearModulus` | 응력 | Pa | 필수 |  |
| `wireDiameter` | 길이 | m | 필수 |  |
| `meanCoilDiameter` | 길이 | m | 필수 |  |
| `activeCoils` | 개수 | – | 필수 |  |
| `springCount` | 개수 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `springRate` | 직선 강성 | N/m |
| `combinedSpringRate` | 직선 강성 | N/m |

**가정**

- springCount는 같은 스프링 여러 개를 나란히(병렬로) 두고 함께 처지게 할 때 쓰는 선택 입력입니다. combinedSpringRate = n·k이고, springRate는 스프링 하나의 상수 그대로입니다.

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "spring.compression-rate.v1",
  "inputs": {
    "shearModulus": "? MPa",
    "wireDiameter": "? mm",
    "meanCoilDiameter": "? mm",
    "activeCoils": "?",
    "springCount": "?  (optional)"
  }
}
```

</details>

<a id="springcompression-static-designv1"></a>
### 압축 코일 스프링 정하중 설계 (응력·밀착 길이·안전율) (Helical compression spring static design (stress, solid length, safety))

`spring.compression-static-design.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

원형 단면 선의 원통 코일 압축 스프링 정하중 확인으로, Bergsträsser 보정 전단 응력, 스프링 상수, 유효 감김수, 선택한 단말 형식의 밀착 길이와 피치, 선재가 항복하는 하중, 그리고 사용 하중과 밀착 상태의 안전율을 계산합니다.

```math
C=\frac{D}{d},\quad K_B=\frac{4C+2}{4C-3},\quad \tau=K_B\frac{8FD}{\pi d^3},\quad k=\frac{d^4G}{8D^3N_a},\quad F_s=k(L_0-L_s),\quad n_s=\frac{S_{sy}}{\tau_s}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `wireDiameter` | 길이 | m | 필수 |  |
| `meanCoilDiameter` | 길이 | m | 필수 |  |
| `shearModulus` | 응력 | Pa | 선택 |  |
| `totalCoils` | 개수 | – | 선택 |  |
| `endType` | 텍스트 | – | 선택 | `plain`, `plain-ground`, `squared`, `squared-ground` |
| `activeCoils` | 개수 | – | 선택 |  |
| `stressFactor` | 텍스트 | – | 선택 | `bergstrasser`, `wahl` |
| `torsionalYieldStrength` | 응력 | Pa | 선택 |  |
| `workingForce` | 힘 | N | 선택; 기본값 0 N |  |
| `deflection` | 길이 | m | 선택; 기본값 0 m |  |
| `freeLength` | 길이 | m | 선택; 기본값 0 m |  |
| `springCount` | 개수 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `springIndex` | 비율 | – |
| `bergstrasserFactor` | 비율 | – |
| `wahlFactor` | 비율 | – |
| `activeCoils` | 개수 | – |
| `springRate` | 직선 강성 | N/m |
| `solidLength` | 길이 | m |
| `yieldForce` | 힘 | N |
| `solidSafeFreeLength` | 길이 | m |
| `freeLengthUsed` | 길이 | m |
| `pitch` | 길이 | m |
| `forceAtSolid` | 힘 | N |
| `stressAtSolid` | 응력 | Pa |
| `safetyFactorAtSolid` | 비율 | – |
| `workingForceUsed` | 힘 | N |
| `workingStress` | 응력 | Pa |
| `workingDeflection` | 길이 | m |
| `workingSafetyFactor` | 비율 | – |
| `fractionalOverrun` | 비율 | – |
| `totalForce` | 힘 | N |
| `combinedSpringRate` | 직선 강성 | N/m |

**가정**

- 단말 형식은 Shigley 표 10-1을 따릅니다: plain(자리감김 없음), plain-ground(1), squared 또는 closed(2), squared-ground(2). 밀착 길이는 plain과 squared가 d(Nt + 1), 연삭한 경우 d·Nt입니다.
- torsionalYieldStrength는 정하중 허용 전단 응력이며, 예를 들어 spring.wire-strength.v1의 compressionAllowableShear입니다.
- freeLength의 기본값은 밀착해도 안전한 길이 Ls + Fsy/k로, 이 길이에서 스프링을 밀착시키면 응력이 정확히 허용 응력에 이릅니다(밀착 시 안전율 1).
- 권장 범위: 스프링 지수 4~12, 유효 감김수 3~15, 밀착까지의 여유 비율 0.15 이상, 밀착 시 안전율 1.2 이상.
- torsionalYieldStrength는 선택입니다. 없으면 항복 하중, 밀착 안전 자유 길이, 안전율을 빼고, 자유 길이 관련 결과는 freeLength가 있어야 나옵니다. workingForce 대신 deflection을 줄 수 있으며, 이때 하중은 k·y입니다.
- stressFactor로 응력 보정 계수를 고릅니다. bergstrasser(생략 시 기본값) KB = (4C + 2)/(4C − 3) 또는 wahl KW = (4C − 1)/(4C − 4) + 0.615/C이며, 둘 다 직접 전단과 곡률을 포함하고 Wahl이 조금 더 높은 응력을 줍니다. 사용한 계수는 bergstrasserFactor 또는 wahlFactor로 돌려줍니다.
- activeCoils를 직접 주거나 totalCoils와 endType을 함께 줍니다. activeCoils만 주면 밀착 길이와 이를 쓰는 결과(solidSafeFreeLength, pitch, 밀착 시 결과)는 빠지고 freeLength도 쓸 수 없습니다. 이 결과가 필요하면 totalCoils와 endType도 함께 주십시오.
- shearModulus와 감김수는 스프링 상수에만 필요합니다. shearModulus가 없거나 activeCoils와 totalCoils가 모두 없으면 응력, Bergsträsser 또는 Wahl 계수, 항복 하중은 그대로 계산하고 springRate, workingDeflection, solidSafeFreeLength(감김수가 없으면 activeCoils도)는 빠집니다. 이때 deflection과 freeLength는 쓸 수 없습니다.
- springCount는 같은 스프링 여러 개를 나란히(병렬로) 두고 하중을 똑같이 나눌 때 쓰는 선택 입력입니다. 힘 입력은 전체 하중이고 스프링 하나가 그 1/n을 받습니다. 응력은 스프링 하나 기준이며, totalForce는 전체 하중, combinedSpringRate = n·k입니다.
- Bergsträsser 계수는 직접 전단과 곡률 효과를 모두 포함합니다. 스프링 상수만 필요하면 spring.compression-rate.v1, 좌굴은 spring.compression-buckling.v1, 서징은 spring.surge-frequency.v1, 변동 하중은 spring.compression-fatigue.v1을 쓰십시오.

**적용 조건**

- 정하중을 받는 원형 단면 선의 원통 코일 압축 스프링
- 스프링 지수가 1보다 충분히 큼, 보통 4~12

**한계**

- 좌굴, 서징, 피로는 별도의 식으로 확인합니다
- 밀착 길이는 공칭값이며, 실제 밀착 높이는 단말 연삭과 코일 공차에 따라 달라집니다

**근거**

- Bergsträsser 보정 전단 응력(선택하면 식 10-4의 Wahl 보정), d⁴G/(8D³Na)로 구한 스프링 상수, 단말 형식 표로 구한 유효 감김수·밀착 길이·피치입니다. 자유 길이의 기본값은 밀착해도 안전한 길이 Ls + Fsy/k입니다. 출처의 예제를 재현합니다.
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 6쪽, 식 10-1과 10-2
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 7쪽, 식 10-4, 10-5와 10-7
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 8쪽, 식 10-9
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 10쪽, 표 10-1
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 28쪽, 식 10-17; 29쪽, 식 10-18~10-21
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 22~26쪽, 예제 10-1
- 기준 테스트: `test_compression_static_shigley_example_10_1`, `test_compression_static_wahl_factor`, `test_compression_static_active_coils_direct`, `test_compression_spring_stress_without_rate_inputs`, `test_parallel_compression_springs_share_the_load`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "spring.compression-static-design.v1",
  "inputs": {
    "wireDiameter": "? mm",
    "meanCoilDiameter": "? mm",
    "shearModulus": "? MPa  (optional)",
    "totalCoils": "?  (optional)",
    "endType": "plain | plain-ground | squared | squared-ground  (optional)",
    "activeCoils": "?  (optional)",
    "stressFactor": "bergstrasser | wahl  (optional)",
    "torsionalYieldStrength": "? MPa  (optional)",
    "workingForce": "0 N  (optional; default 0 N)",
    "deflection": "0 m  (optional; default 0 m)",
    "freeLength": "0 m  (optional; default 0 m)",
    "springCount": "?  (optional)"
  }
}
```

</details>

<a id="springdisc-springv1"></a>
### 접시 스프링 하중·응력·적층·피로 수명 (Disc (Belleville) spring force, stresses, stacking and fatigue life)

`spring.disc-spring.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

핸드북의 유효 외경을 쓴 알멘-라슬로 식으로 접시 스프링 하나를 계산합니다. 처짐에서의 하중과 스프링 상수, 평평해질 때의 하중, 네 위험점의 응력을 구하고, 직렬·병렬로 쌓은 적층의 하중, 처짐, 길이를 구합니다. 최소(예압) 처짐이 있으면 위험점의 응력 범위와 그 디스크의 DIN 2093 그룹에 대한 피로 수명도 구합니다.

```math
F=\frac{4E\,K_4^2\,s}{(1-\mu^2)K_1D_a^2}\left[K_4^2\left(h-\frac{s}{2}\right)(h-s)\,t+t^3\right],\quad D_a=D-2t\left(\sin\alpha+\frac{\cos\alpha}{6}\right)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `outerDiameter` | 길이 | m | 필수 |  |
| `innerDiameter` | 길이 | m | 필수 |  |
| `thickness` | 길이 | m | 필수 |  |
| `freeConeHeight` | 길이 | m | 선택 |  |
| `freeHeight` | 길이 | m | 선택 |  |
| `elasticModulus` | 응력 | Pa | 필수 |  |
| `poissonRatio` | 비율 | – | 필수 |  |
| `deflection` | 길이 | m | 선택 |  |
| `stackDeflection` | 길이 | m | 선택 |  |
| `minimumDeflection` | 길이 | m | 선택 |  |
| `minimumStackDeflection` | 길이 | m | 선택 |  |
| `discsInSeries` | 개수 | – | 선택 |  |
| `discsInParallel` | 개수 | – | 선택 |  |
| `reducedThickness` | 길이 | m | 선택 |  |
| `forceDiameter` | 텍스트 | – | 선택 | `effective`, `nominal` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `diameterRatio` | 비율 | – |
| `coneAngle` | 각도 | rad |
| `effectiveOuterDiameter` | 길이 | m |
| `k1` | 비율 | – |
| `k2` | 비율 | – |
| `k3` | 비율 | – |
| `k4` | 비율 | – |
| `flatForce` | 힘 | N |
| `flatCompressiveStress` | 응력 | Pa |
| `freeStackLength` | 길이 | m |
| `proportionCheck` | 텍스트 | – |
| `deflectionPerDisc` | 길이 | m |
| `force` | 힘 | N |
| `stackForce` | 힘 | N |
| `stackDeflection` | 길이 | m |
| `loadedStackLength` | 길이 | m |
| `springRate` | 직선 강성 | N/m |
| `stackSpringRate` | 직선 강성 | N/m |
| `stressPoint0` | 응력 | Pa |
| `stressPoint1` | 응력 | Pa |
| `stressPoint2` | 응력 | Pa |
| `stressPoint3` | 응력 | Pa |
| `minimumForce` | 힘 | N |
| `stressPoint2Minimum` | 응력 | Pa |
| `stressPoint3Minimum` | 응력 | Pa |
| `criticalPoint` | 개수 | – |
| `fatigueGroup` | 개수 | – |
| `fatigueLife` | 개수 | – |
| `fatigueLifeRange` | 텍스트 | – |

**가정**

- 디스크 하나의 outerDiameter D, innerDiameter d, thickness t와 원뿔 높이 h(freeConeHeight, 또는 freeHeight l0 = h + t)를 줍니다. 재료의 elasticModulus와 poissonRatio는 입력값입니다(스프링강은 약 206000 N/mm²와 0.3).
- forceDiameter 'effective'(기본)는 핸드북의 Da, 즉 모서리 반경 r = t/6일 때 하중을 받는 접촉원 지름을 쓰며, 핸드북은 이쪽이 측정 하중에 더 가깝다고 했습니다. 'nominal'은 DIN 2092와 카탈로그처럼 D를 씁니다(그 하중은 약 6~11 % 낮음). K1은 항상 D/d로 구합니다.
- 접촉면이 있는 디스크(그룹 3과 그룹 2 일부)는 reducedThickness t′를 줍니다. 그러면 h′ = l0 − t′와 식 13의 계수 K4를 씁니다. 없으면 K4 = 1입니다.
- deflection은 디스크 한 장의 처짐이며(적층 전체면 stackDeflection을 주고 discsInSeries로 나눔), 원뿔 높이 이하입니다. 적층: discsInSeries ns(처짐이 더해짐)와 세트당 discsInParallel np(하중이 더해짐)이며 디스크 사이 마찰은 무시합니다. L0 = ns·(h + np·t).
- 압축 응력은 음수입니다. 핸드북의 한계는 평평할 때(정적) σ0 ≤ 1600 N/mm², 동적일 때 σ2, σ3 ≤ 그룹 1, 2, 3에서 각각 1300, 1250, 1200 N/mm²입니다.
- minimumDeflection(예압, 보통 h의 15~20 %)을 주면 피로 수명은 점 2와 3 중 σmax − 0.5·σmin이 큰 점에서, 두께로 정한 그룹(그룹 1 t < 1.25 mm, 그룹 2 6 mm까지, 그룹 3 16 mm까지)의 핸드북 근사식으로 구합니다. 근사식은 10⁴~2·10⁶ 사이클 범위입니다.

**적용 조건**

- D/d 약 1.3~2.5, h/t 약 1.5 이하이고 평평해질 때까지 탄성 범위에서 처지는 강제 접시 스프링
- 같은 디스크를 직렬, 병렬, 또는 병렬 세트를 직렬로 쌓은 적층

**한계**

- 병렬 디스크 사이와 가이드와의 마찰은 포함하지 않습니다. 마찰은 누를 때 하중을 높이고 풀 때 하중을 낮춥니다
- h/t가 약 1.3보다 큰 적층은 고르게 처지지 않아 디스크마다 처짐이 달라집니다
- 수명 식은 10⁴~2·10⁶ 사이클 범위의 핸드북 선도에 맞춘 근사식입니다

**근거**

- 핸드북의 유효 외경을 쓴 디스크 하나의 알멘-라슬로 하중 F = 4E·K4²·s/((1 − μ²)·K1·Da²)·[K4²·(h − s/2)·(h − s)·t + t³](식 10, 12), Da = D − 2t·(sin α + (1/6)·cos α), α = atan(2h/(D − d))(식 9), δ = D/d로 구한 K1(식 11, Da가 아닌 공칭 D 사용), 점 0~3의 응력(식 14~17, Da 사용), K2와 K3(식 18, 19), 접촉면이 있는 디스크의 K4(식 13, 줄인 두께 t′와 h′ = H − t′ 사용), 직렬·병렬 적층(식 1~3), 세 그룹의 피로 수명(식 20~22, σmax − 0.5·σmin이 큰 점에서)입니다. 예제 1(80-41-4, h 2.2 mm, 직렬 6장, s 0.9와 1.32 mm)을 재현합니다: α 6.4°, Da 77.78 mm, K1 0.6841, K2 1.2086, K3 1.3589, F 14396과 20051 N(책 14390과 20050), σ0 −1103, σ2 654와 1032, σ3 815와 1149 N/mm², 수명 1.32·10⁶ 사이클. K1에 Da를 넣으면 재현되지 않습니다. 예제 2(접촉면이 있는 그룹 3, 200-102-14, t′ 13.1)는 Da 대신 공칭 D를 쓸 때만 0.5 % 이내로 재현되며(DIN 2092와 카탈로그는 D를 씀), 이를 위해 'nominal' 하중 지름을 둡니다. 식 17은 + K3·t 앞에서 괄호가 닫히게 인쇄되어 있지만, 두 항을 함께 묶는 예제의 괄호를 따랐습니다. 점 1은 마이너스 부호 없이 인쇄되어 있지만 본문은 점 0과 1을 압축으로 설명하므로 압축으로 나타냅니다.
- `SRC-MACHINERYS-HANDBOOK-32-01`: Machinery's Handbook, 32nd edition (Oberg et al., Industrial Press, 2024), 'Disc Springs', 'Disc Spring Stacking' 식 (1)~(3), 'Disc Spring Forces and Stresses' 식 (4)~(19), 'Disc Spring Fatigue Life' 식 (20)~(25), 인쇄 쪽 345-357 (PDF 359-371쪽), 예제 1과 2
- 기준 테스트: `test_disc_spring_handbook_example_1`, `test_disc_spring_contact_flats_example_2`, `test_disc_spring_stacking_and_units`, `test_disc_spring_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "spring.disc-spring.v1",
  "inputs": {
    "outerDiameter": "? mm",
    "innerDiameter": "? mm",
    "thickness": "? mm",
    "freeConeHeight": "? mm  (optional)",
    "freeHeight": "? mm  (optional)",
    "elasticModulus": "? MPa",
    "poissonRatio": "?",
    "deflection": "? mm  (optional)",
    "stackDeflection": "? mm  (optional)",
    "minimumDeflection": "? mm  (optional)",
    "minimumStackDeflection": "? mm  (optional)",
    "discsInSeries": "?  (optional)",
    "discsInParallel": "?  (optional)",
    "reducedThickness": "? mm  (optional)",
    "forceDiameter": "effective | nominal  (optional)"
  }
}
```

</details>

<a id="springextension-designv1"></a>
### 인장 코일 스프링 설계 (초기 장력·훅 응력) (Helical extension spring design (initial tension, hook stresses))

`spring.extension-design.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

전체 고리 훅이 있는 밀착 감김 원통 코일 인장 스프링의 정하중 확인으로, 스프링 상수, 훅 안쪽 기준 자유 길이, 권장 범위와 비교한 초기 장력 응력, 몸체 전단 응력, 훅의 굽힘·비틀림 응력과 각각의 안전율을 계산합니다.

```math
N_a=N_b+\frac{G}{E},\quad k=\frac{d^4G}{8D^3N_a},\quad F=F_i+ky,\quad \sigma_A=F\left[(K)_A\frac{16D}{\pi d^3}+\frac{4}{\pi d^2}\right],\quad (K)_A=\frac{4C_1^2-C_1-1}{4C_1(C_1-1)},\quad \tau_B=(K)_B\frac{8FD}{\pi d^3},\quad (K)_B=\frac{4C_2-1}{4C_2-4}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `wireDiameter` | 길이 | m | 필수 |  |
| `meanCoilDiameter` | 길이 | m | 필수 |  |
| `bodyCoils` | 개수 | – | 필수 |  |
| `shearModulus` | 응력 | Pa | 필수 |  |
| `elasticModulus` | 응력 | Pa | 필수 |  |
| `initialTension` | 힘 | N | 선택 |  |
| `maximumForce` | 힘 | N | 선택 |  |
| `hookBendRadius` | 길이 | m | 선택 |  |
| `hookTorsionRadius` | 길이 | m | 선택 |  |
| `tensileStrength` | 응력 | Pa | 선택 |  |
| `springCount` | 개수 | – | 선택 |  |
| `bodyAllowableFraction` | 비율 | – | 선택; 기본값 0.45 |  |
| `hookTorsionFraction` | 비율 | – | 선택; 기본값 0.4 |  |
| `hookBendingFraction` | 비율 | – | 선택; 기본값 0.75 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `springIndex` | 비율 | – |
| `bergstrasserFactor` | 비율 | – |
| `activeCoils` | 개수 | – |
| `springRate` | 직선 강성 | N/m |
| `freeLength` | 길이 | m |
| `deflection` | 길이 | m |
| `loadedLength` | 길이 | m |
| `initialStress` | 응력 | Pa |
| `preferredInitialStressMinimum` | 응력 | Pa |
| `preferredInitialStressMaximum` | 응력 | Pa |
| `bodyStress` | 응력 | Pa |
| `bodySafetyFactor` | 비율 | – |
| `hookBendingStress` | 응력 | Pa |
| `hookBendingSafetyFactor` | 비율 | – |
| `hookTorsionStress` | 응력 | Pa |
| `hookTorsionSafetyFactor` | 비율 | – |
| `maximumForcePerSpring` | 힘 | N |
| `combinedSpringRate` | 직선 강성 | N/m |

**가정**

- hookBendRadius r1은 훅 고리의 평균 반지름(밑동의 굽힘, A점)이고, hookTorsionRadius r2는 훅이 몸체에서 나오는 곳의 굽힘 반지름(비틀림, B점)입니다. C1 = 2r1/d, C2 = 2r2/d.
- 자유 길이는 훅 안쪽에서 잰 L0 = 2(D − d) + (Nb + 1)d이며, 훅은 유효 감김수에 G/E를 더합니다.
- 권장 초기 응력 범위는 Shigley의 경험식 33 500/exp(0.105C) ± 1000(4 − (C − 3)/6.5) psi이며, 곡률 보정을 하지 않은 값입니다.
- 허용 비율의 기본값은 냉간 인발 또는 경화·뜨임 강에 대한 Shigley 표 10-7입니다: 몸체 0.45·Sut, 훅 비틀림 0.40·Sut, 훅 굽힘 0.75·Sut. 스테인리스나 비철 선재는 0.35, 0.30, 0.55를 쓰십시오(spring.wire-strength.v1이 이 응력을 줍니다).
- 초기 장력보다 작은 하중에서는 스프링이 늘어나지 않으므로 처짐은 0입니다.
- hookBendRadius, hookTorsionRadius, tensileStrength는 선택 입력입니다. 훅 반경이 없으면 그 훅의 응력(과 안전율)이 빠지고, tensileStrength가 없으면 안전율이 빠집니다. 스프링 상수, 길이, 몸체 응력은 그대로 계산합니다.
- springCount는 같은 인장 스프링 여러 개를 나란히(병렬로) 두고 하중을 똑같이 나눌 때 쓰는 선택 입력입니다. 이때 maximumForce는 전체 하중이고, 스프링 하나가 그 1/n(maximumForcePerSpring)을 받습니다. 응력, 처짐, 길이는 스프링 하나 기준이며 combinedSpringRate = n·k입니다.
- 스프링 상수와 길이만 필요하면 initialTension과 maximumForce는 선택 입력입니다. maximumForce가 없으면 몸체·훅 응력과 그 안전율, deflection, loadedLength, maximumForcePerSpring이 빠지고, initialTension이 없으면 initialStress, deflection, loadedLength가 빠집니다.

**적용 조건**

- 전체 고리 기계 훅이 있는 밀착 감김 원형 단면 선 인장 스프링

**한계**

- 다른 훅 형상은 별도의 응력 계수가 필요합니다
- 정하중만 다루며, 훅의 피로는 확인하지 않습니다

**근거**

- 밀착 감김 인장 스프링: Na = Nb + G/E로 구한 스프링 상수, 훅 안쪽 기준 자유 길이, 권장 범위와 비교한 보정 전 초기 응력, Bergsträsser 몸체 응력, 그리고 곡률 계수를 적용한 A점 굽힘과 B점 비틀림의 훅 응력입니다. 출처의 예제를 재현합니다.
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 73쪽, 식 10-34와 10-35
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 74쪽, 식 10-36과 10-37
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 76쪽, 식 10-38; 77쪽, 식 10-39와 10-40
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 78쪽, 식 10-41; 79쪽, 표 10-7
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 80~85쪽, 예제 10-6
- 기준 테스트: `test_extension_spring_rate_without_loads`, `test_extension_spring_with_loads`, `test_extension_spring_shigley_example_10_6`, `test_extension_spring_without_hooks_or_strength`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "spring.extension-design.v1",
  "inputs": {
    "wireDiameter": "? mm",
    "meanCoilDiameter": "? mm",
    "bodyCoils": "?",
    "shearModulus": "? MPa",
    "elasticModulus": "? MPa",
    "initialTension": "? N  (optional)",
    "maximumForce": "? N  (optional)",
    "hookBendRadius": "? mm  (optional)",
    "hookTorsionRadius": "? mm  (optional)",
    "tensileStrength": "? MPa  (optional)",
    "springCount": "?  (optional)",
    "bodyAllowableFraction": "0.45  (optional; default 0.45)",
    "hookTorsionFraction": "0.4  (optional; default 0.4)",
    "hookBendingFraction": "0.75  (optional; default 0.75)"
  }
}
```

</details>

<a id="springsurge-frequencyv1"></a>
### 코일 스프링 서징 고유진동수 (Helical spring surge (natural) frequency)

`spring.surge-frequency.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

스프링 상수와 유효 감김부의 질량으로 구한 원통 코일 스프링의 1차 서징 진동수로, 양 끝이 평행한 평판에 놓인 경우와 한쪽 끝은 평판, 다른 끝은 자유인 경우를 다룹니다.

```math
k=\frac{d^4G}{8D^3N_a},\quad m=\frac{\pi^2d^2DN_a\rho}{4},\quad f=\frac{1}{2}\sqrt{\frac{k}{m}}\ \text{(both ends on plates)},\quad f=\frac{1}{4}\sqrt{\frac{k}{m}}\ \text{(one end free)}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `wireDiameter` | 길이 | m | 필수 |  |
| `meanCoilDiameter` | 길이 | m | 필수 |  |
| `activeCoils` | 개수 | – | 필수 |  |
| `shearModulus` | 응력 | Pa | 필수 |  |
| `density` | 밀도 | kg/m³ | 필수 |  |
| `endCondition` | 텍스트 | – | 필수 | `both-ends-on-plates`, `one-end-free` |
| `excitationFrequency` | 진동수 | Hz | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `springRate` | 직선 강성 | N/m |
| `activeCoilMass` | 질량 | kg |
| `surgeFrequency` | 진동수 | Hz |
| `frequencyRatio` | 비율 | – |
| `maximumExcitationFrequency` | 진동수 | Hz |

**가정**

- both-ends-on-plates는 평행한 두 평판 사이에 끼워진 스프링이며 그중 한 평판이 스프링을 구동할 수 있습니다(밸브 스프링, 캠 종동절 스프링). one-end-free는 한쪽 끝이 구동하는 평판에 닿고 다른 끝은 자유입니다.
- 움직이는 질량으로는 유효 감김부만 셉니다. 자리감김, 리테이너, 움직이는 하중은 포함하지 않습니다.
- 서지 주파수는 가진 주파수의 15~20배 이상으로 두는 것이 좋습니다. maximumExcitationFrequency는 f/20이고, frequencyRatio는 excitationFrequency와 비교한 값으로 가진 주파수를 줄 때만 보여 줍니다.
- 강선의 밀도는 약 7850 kg/m³입니다.

**적용 조건**

- 피치가 균일한 원통 코일 압축 또는 인장 스프링

**한계**

- 무효 자리감김과 부착된 질량은 포함하지 않습니다
- 15~20배 규칙은 지침이며 공진이 없음을 보장하지는 않습니다

**근거**

- 파동 방정식에서 구한 원통 코일 스프링의 1차 서징 진동수로, 두 평판 사이에서는 ½√(k/m), 한쪽 끝이 자유이면 ¼√(k/m)이며 m은 유효 감김부의 질량입니다. 출처의 예제를 재현합니다.
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 49쪽, 식 10-25와 10-26
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 50쪽, 식 10-27
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 62쪽, 예제 10-4 (d)
- 기준 테스트: `test_surge_frequency_shigley_example_10_4`, `test_speed_outputs_are_left_out_without_a_speed`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "spring.surge-frequency.v1",
  "inputs": {
    "wireDiameter": "? mm",
    "meanCoilDiameter": "? mm",
    "activeCoils": "?",
    "shearModulus": "? MPa",
    "density": "? kg/m³",
    "endCondition": "both-ends-on-plates | one-end-free",
    "excitationFrequency": "? Hz  (optional)"
  }
}
```

</details>

<a id="springtorsion-designv1"></a>
### 비틀림 코일 스프링 설계 (굽힘 응력·각 강성) (Helical torsion spring design (bending stress, angular rate))

`spring.torsion-design.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

원형 단면 선의 비틀림 코일 스프링 정하중 확인으로, 곡률 계수 Ki를 적용한 안쪽 섬유의 굽힘 응력, 직선 끝단을 포함한 각 강성과 회전각, 하중을 받을 때 줄어드는 코일 지름과 핀 틈새를 계산합니다.

```math
K_i=\frac{4C^2-C-1}{4C(C-1)},\quad \sigma=K_i\frac{32M}{\pi d^3},\quad N_a=N_b+\frac{l_1+l_2}{3\pi D},\quad k'=\frac{d^4E}{10.8DN_a},\quad \theta_c'=\frac{10.8MDN_b}{d^4E},\quad D'=\frac{N_bD}{N_b+\theta_c'}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `wireDiameter` | 길이 | m | 필수 |  |
| `meanCoilDiameter` | 길이 | m | 필수 |  |
| `bodyTurns` | 개수 | – | 필수 |  |
| `elasticModulus` | 응력 | Pa | 필수 |  |
| `moment` | 토크 | N·m | 선택 |  |
| `bendingYieldStrength` | 응력 | Pa | 선택 |  |
| `endLength1` | 길이 | m | 선택; 기본값 0 m |  |
| `endLength2` | 길이 | m | 선택; 기본값 0 m |  |
| `pinDiameter` | 길이 | m | 선택; 기본값 0 m |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `springIndex` | 비율 | – |
| `stressCorrectionFactor` | 비율 | – |
| `bendingStress` | 응력 | Pa |
| `yieldMoment` | 토크 | N·m |
| `safetyFactor` | 비율 | – |
| `activeTurns` | 개수 | – |
| `torsionalStiffness` | 비틀림 강성 | N·m/rad |
| `torquePerTurn` | 토크 | N·m |
| `angularDeflection` | 각도 | rad |
| `bodyAngularDeflection` | 각도 | rad |
| `loadedMeanDiameter` | 길이 | m |
| `loadedInsideDiameter` | 길이 | m |
| `pinClearance` | 길이 | m |

**가정**

- 모멘트는 코일을 더 조이는 방향(비틀림 스프링의 일반적인 사용 방향)으로 작용해 코일 지름을 줄이며, 이때 안쪽 섬유 계수 Ki가 지배합니다.
- Shigley의 권장대로 코일 사이와 축심(아버)과의 마찰을 고려해 이론값 10.2(= 64/2π) 대신 10.8을 씁니다. torsionalStiffness는 한 바퀴당 강성을 2π로 나눈 값입니다.
- endLength1과 endLength2는 직선 접선 끝단의 길이(기본값 0)이며, (l1 + l2)/(3πD) 감김을 더합니다.
- bendingYieldStrength는 선재의 굽힘 항복강도로, 예를 들어 spring.wire-strength.v1의 torsionSpringBendingYield를 씁니다. yieldMoment는 응력이 이 값에 이르는 모멘트입니다. 선택 입력이며, 없으면 yieldMoment와 safetyFactor는 빠지고 응력과 강성은 그대로 계산합니다.
- pinDiameter(기본값 0)로 pinClearance = D' − d − Dp를 구하며, 핀이 없으면 틈새는 하중 상태의 안지름과 같습니다. 피로는 다루지 않습니다.
- moment는 선택 입력입니다. 없으면 스프링 지수, Ki, 유효 감김수, 각 강성, yieldMoment를 계산하고, 모멘트가 필요한 bendingStress, safetyFactor, 회전각, 하중 시 코일 지름, pinClearance는 빠집니다.

**적용 조건**

- 코일을 조이는 방향으로 하중을 받는 원형 단면 선 비틀림 코일 스프링
- 정적 모멘트

**한계**

- 코일을 푸는 방향의 하중은 응력 계수와 지름 변화를 바꿉니다
- 비틀림 스프링의 피로는 포함하지 않습니다

**근거**

- 비틀림 코일 스프링: Ki를 적용한 안쪽 섬유 굽힘 응력, 직선 끝단을 포함한 등가 유효 감김수, 한 바퀴당 강성 d⁴E/(10.8·D·Na)(10.8은 코일 마찰을 포함), 하중 상태의 코일 지름과 핀 틈새입니다. 출처의 예제를 재현합니다.
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 94쪽, 식 10-43과 10-44
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 99쪽, 식 10-48
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 100쪽, 식 10-50~10-52
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 101쪽, 식 10-53과 10-54; 102쪽, 식 10-55
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 107~111쪽, 예제 10-8
- 기준 테스트: `test_torsion_spring_rate_without_moment`, `test_torsion_spring_with_moment`, `test_torsion_spring_shigley_example_10_8`, `test_torsion_spring_without_yield_strength`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "spring.torsion-design.v1",
  "inputs": {
    "wireDiameter": "? mm",
    "meanCoilDiameter": "? mm",
    "bodyTurns": "?",
    "elasticModulus": "? MPa",
    "moment": "? N·m  (optional)",
    "bendingYieldStrength": "? MPa  (optional)",
    "endLength1": "0 m  (optional; default 0 m)",
    "endLength2": "0 m  (optional; default 0 m)",
    "pinDiameter": "0 m  (optional; default 0 m)"
  }
}
```

</details>

<a id="springwire-strengthv1"></a>
### 스프링 강선 인장강도와 허용응력 (Spring wire tensile strength and allowable stresses)

`spring.wire-strength.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

Sut = A/d^m으로 구한 일반 스프링 강선의 최소 인장 강도와, 압축·인장·비틀림 스프링 식에 필요한 정하중 허용 응력을 Sut에 대한 비율로 줍니다.

```math
S_{ut}=\frac{A}{d^{m}},\quad S_{sy}=f_c S_{ut},\quad S_{su}=0.67S_{ut},\quad S_{y,\mathrm{bend}}=f_b S_{ut}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `wireDiameter` | 길이 | m | 필수 |  |
| `material` | 텍스트 | – | 필수 | `music-wire`, `oil-tempered`, `hard-drawn`, `chrome-vanadium`, `chrome-silicon`, `stainless-302`, `phosphor-bronze` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `tensileStrength` | 응력 | Pa |
| `compressionAllowableShear` | 응력 | Pa |
| `torsionalUltimateStrength` | 응력 | Pa |
| `extensionBodyAllowableShear` | 응력 | Pa |
| `extensionHookAllowableShear` | 응력 | Pa |
| `extensionHookAllowableBending` | 응력 | Pa |
| `torsionSpringBendingYield` | 응력 | Pa |
| `exponent` | 비율 | – |
| `materialClass` | 텍스트 | – |

**가정**

- A와 m은 Shigley 표 10-4의 SI 상수(d는 mm, Sut은 MPa)이며, 표의 지름 범위를 벗어난 입력은 거부합니다.
- compressionAllowableShear는 세팅(프리세팅)하지 않은 압축 스프링의 정하중 최대 허용 응력입니다(피아노선·냉간 인발선 Sut의 45 %, 경화·뜨임 탄소강 및 저합금강선 50 %, 스테인리스·비철 35 %). spring.compression-static-design.v1의 torsionalYieldStrength로 쓰십시오.
- 인장 스프링 허용 응력은 Shigley 표 10-7의 몸체 범위 하한을 따릅니다(강 45 %, 스테인리스·비철 35 %). 훅 비틀림은 40 % 또는 30 %, 훅 굽힘은 75 % 또는 55 %입니다.
- torsionSpringBendingYield는 재료 분류에 따라 Sut의 0.78, 0.87 또는 0.61배이며, spring.torsion-design.v1에 씁니다.
- torsionalUltimateStrength 0.67·Sut은 spring.compression-fatigue.v1에서 쓰는 Ssu입니다.

**적용 조건**

- 표에 나온 재료의 원형 단면 스프링 강선, 표의 지름 범위 안
- 세팅하지 않은 스프링의 정하중 허용 응력

**한계**

- Sut은 최소 강도 추정값이며, 공급자 성적서가 우선합니다
- 허용 비율은 정하중용이며, 피로는 spring.compression-fatigue.v1이 필요합니다

**근거**

- 출처 표의 SI 상수로 로그-로그 근사식 Sut = A/d^m에서 스프링 강선의 최소 인장 강도를 구하고, 허용 응력이나 항복 응력은 표의 Sut 비율로 구합니다. SI 상수의 반올림 범위 안에서 출처 예제들의 인장 강도를 재현합니다.
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 18쪽, 식 10-14와 표 10-4
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 21쪽, 표 10-6
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 54쪽, 식 10-30
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 79쪽, 표 10-7
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 103쪽, 식 10-57
- `SRC-SHIGLEY9-CH10-SLIDES-01`: https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf, PDF 23쪽, 예제 10-1; 58쪽, 예제 10-4; 83쪽, 예제 10-6; 108쪽, 예제 10-8
- 기준 테스트: `test_wire_strength_matches_shigley_examples`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "spring.wire-strength.v1",
  "inputs": {
    "wireDiameter": "? mm",
    "material": "music-wire | oil-tempered | hard-drawn | chrome-vanadium | chrome-silicon | stainless-302 | phosphor-bronze"
  }
}
```

</details>
