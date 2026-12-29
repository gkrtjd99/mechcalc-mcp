# 기어

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../gear.md)

- [스퍼기어 물림률 (이끝원·기초원·중심거리)](#gearcontact-ratiov1)
- [헬리컬기어 치수 (치직각 방식)](#gearhelical-geometryv1)
- [기어 이 굽힘 응력 (루이스식·속도계수)](#gearlewis-bending-stressv1)
- [유성 기어 감속비 (윌리스 식)](#gearplanetary-ratiov1)
- [스퍼기어 치면 접촉 응력 (헤르츠)](#gearspur-contact-stressv1)
- [스퍼기어 치수: 피치원 지름·이끝원·중심거리 (모듈·잇수)](#gearspur-geometryv1)
- [직선 베벨기어 피치 원추각·원추거리·치면 하중](#gearstraight-bevel-geometryv1)
- [스퍼·헬리컬기어 치면 하중 (접선·반경·축방향)](#geartooth-forcesv1)
- [기어열 감속비·출력 속도·토크 (잇수)](#geartrain-ratiov1)
- [웜기어 치수·효율·자립 조건](#gearworm-geometry-efficiencyv1)

<a id="gearcontact-ratiov1"></a>
### 스퍼기어 물림률 (이끝원·기초원·중심거리) (Contact ratio of a spur gear pair from tip and base circles)

`gear.contact-ratio.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

실제 이끝원·기초원 지름과 실제 중심거리로부터 외접 인벌류트 스퍼기어 쌍의 정면 물림률을 구하고, 물림 압력각, 물림 길이, 인벌류트 간섭 여부도 함께 냅니다. 전위 기어와 중심거리를 늘린 경우에도 쓸 수 있습니다.

```math
\cos\alpha_w=\frac{r_{b1}+r_{b2}}{a},\quad g_\alpha=\sqrt{r_{a1}^2-r_{b1}^2}+\sqrt{r_{a2}^2-r_{b2}^2}-a\sin\alpha_w,\quad p_b=\frac{\pi d_{b1}}{z_1},\quad \varepsilon_\alpha=\frac{g_\alpha}{p_b}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `pinionTipDiameter` | 길이 | m | 필수 |  |
| `gearTipDiameter` | 길이 | m | 필수 |  |
| `pinionBaseDiameter` | 길이 | m | 필수 |  |
| `gearBaseDiameter` | 길이 | m | 필수 |  |
| `centreDistance` | 길이 | m | 필수 |  |
| `pinionTeeth` | 개수 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `workingPressureAngle` | 각도 | rad |
| `pathOfContact` | 길이 | m |
| `basePitch` | 길이 | m |
| `contactRatio` | 비율 | – |
| `interference` | 텍스트 | – |

**가정**

- 이끝원까지 인벌류트 치면인 외접 스퍼기어 쌍. 헬리컬기어 쌍은 축직각 기초원 지름을 넣으면 정면 물림률만 나오며, 겹침 물림률 b·tan β/pt는 따로 더해야 합니다.
- 물림 압력각은 실제 중심거리로 정해지며, 중심거리가 표준보다 크면 물림률이 낮아집니다.
- 이끝 모따기, 이끝 수정, 백래시는 반영하지 않으며, 이들은 실제 물림 길이를 줄입니다.
- interference는 상대 기어의 이끝이 기초원 접점 아래로 들어가는 쪽 치면을 알려 주는 기하학적 검토이며, 공구 언더컷 검토는 아닙니다.
- 표준 중심거리의 표준 보통이 기어는 gear.spur-geometry.v1이 모듈과 잇수만으로 같은 결과를 바로 줍니다.

**적용 조건**

- 전위 기어를 포함한 외접 인벌류트 스퍼기어 쌍
- 기어쌍이 물리는 범위의 임의 중심거리

**한계**

- 정면 물림률만 계산하며 헬리컬기어의 겹침 물림률은 더하지 않음
- 이끝 모따기, 이끝 수정, 언더컷은 모델링하지 않음

**근거**

- 이끝원과 기초원 반지름으로 구한 물림 길이를 법선 피치로 나누고, 물림 압력각은 기초원 반지름과 실제 중심거리로 구합니다. NPTEL 4강 예제 1의 풀이 II(물림 길이 11.854 mm, 물림률 1.607)와 중심거리를 늘렸을 때의 압력각 22.21°를 재현합니다.
- `SRC-NPTEL-MD2-GEARS-L02`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_2.pdf, 14쪽, 식 (2.13)과 (2.14); 12-13쪽, 식 (2.6)과 (2.7)
- `SRC-NPTEL-MD2-GEARS-L04`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_4.pdf, 5-6쪽, 예제 1, 풀이 II와 (e)항
- `SRC-KHK-GTR-INVOLUTE-01`: https://khkgears.net/new/gear_knowledge/gear_technical_reference/involute_gear_profile.html, 3.3절, 식 (3.4)와 (3.5)
- 기준 테스트: `test_contact_ratio_nptel_solution_2`, `test_contact_ratio_stretched_centre_distance`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gear.contact-ratio.v1",
  "inputs": {
    "pinionTipDiameter": "? mm",
    "gearTipDiameter": "? mm",
    "pinionBaseDiameter": "? mm",
    "gearBaseDiameter": "? mm",
    "centreDistance": "? mm",
    "pinionTeeth": "?"
  }
}
```

</details>

<a id="gearhelical-geometryv1"></a>
### 헬리컬기어 치수 (치직각 방식) (Helical gear geometry, normal module system)

`gear.helical-geometry.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

치직각 모듈 방식으로 주어진 평행축 헬리컬기어 쌍의 축직각 모듈과 축직각 압력각, 피치원·기초원·이끝원·이뿌리원 지름, 표준 중심거리, 치직각·축직각·축방향 피치, 상당 평기어 잇수를 구합니다.

```math
m_t=\frac{m_n}{\cos\beta},\quad \tan\alpha_t=\frac{\tan\alpha_n}{\cos\beta},\quad d=z\,m_t,\quad d_b=d\cos\alpha_t,\quad a=\frac{(z_1+z_2)m_n}{2\cos\beta},\quad p_x=\frac{\pi m_t}{\tan\beta},\quad z_v=\frac{z}{\cos^3\beta}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `normalModule` | 길이 | m | 필수 |  |
| `helixAngle` | 각도 | rad | 필수 |  |
| `pinionTeeth` | 개수 | – | 필수 |  |
| `gearTeeth` | 개수 | – | 선택 |  |
| `normalPressureAngle` | 각도 | rad | 선택; 기본값 20 deg |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `transverseModule` | 길이 | m |
| `transversePressureAngle` | 각도 | rad |
| `pinionPitchDiameter` | 길이 | m |
| `gearPitchDiameter` | 길이 | m |
| `pinionBaseDiameter` | 길이 | m |
| `gearBaseDiameter` | 길이 | m |
| `addendum` | 길이 | m |
| `dedendum` | 길이 | m |
| `pinionTipDiameter` | 길이 | m |
| `gearTipDiameter` | 길이 | m |
| `pinionRootDiameter` | 길이 | m |
| `gearRootDiameter` | 길이 | m |
| `centreDistance` | 길이 | m |
| `normalPitch` | 길이 | m |
| `transversePitch` | 길이 | m |
| `axialPitch` | 길이 | m |
| `pinionVirtualTeeth` | 개수 | – |
| `gearVirtualTeeth` | 개수 | – |
| `gearRatio` | 비율 | – |

**가정**

- 치직각 모듈 방식(호브가 치직각 단면에서 표준 랙): normalModule과 normalPressureAngle(기본 20°)이 표준값이며, 축직각 값은 비틀림각으로부터 정해집니다.
- 전위 없는 보통이: 이끝 높이 1·mn, 이뿌리 높이 1.25·mn, 표준 중심거리. 평행축 기어쌍의 두 기어는 비틀림각이 같고 방향은 반대입니다.
- 상당 잇수 z/cos³β는 헬리컬기어의 루이스 치형계수나 AGMA 형상계수를 읽을 때 쓰는 상당 평기어의 잇수입니다.
- 축방향 피치는 치폭을 정할 때 씁니다. 치폭이 축방향 피치 1개 이상이면 겹침 물림률이 1 이상이 됩니다(NPTEL 예제는 축방향 피치의 1.2배를 씀).
- 축방향 스러스트를 포함한 치면 하중은 비틀림각을 넣어 gear.tooth-forces.v1에서 구합니다.
- gearTeeth는 선택 입력입니다. 없으면 피니언만 따로 계산하고, 상대 기어의 지름, 중심거리, 상대 기어의 상당 잇수, 기어비는 빠집니다.

**적용 조건**

- 치직각 모듈 방식의 평행축 헬리컬기어
- 표준 중심거리, 전위 없음

**한계**

- 전위 헬리컬기어는 중심거리와 이끝원 지름이 달라짐
- 겹침(치폭 방향) 물림률은 계산하지 않음

**근거**

- 치직각 모듈 헬리컬 관계식이며, NPTEL 12강 문제 2(mn = 4, β = 30°, z = 18/72)의 축직각 모듈·압력각, 지름, 피치, 상당 잇수와 KHK 표 4.9의 기준 피치원·기초원 지름 및 축직각 압력각을 재현합니다.
- `SRC-NPTEL-MD2-GEARS-L12`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_12.pdf, 5쪽, 문제 2, 1-12단계; 6쪽, 상당 잇수
- `SRC-KHK-GTR-DIMENSIONS-01`: https://khkgears.net/new/gear_knowledge/gear_technical_reference/calculation_gear_dimensions.html, 4.3절 (1), 표 4.9
- 기준 테스트: `test_helical_geometry_nptel_lecture_12_problem_2`, `test_helical_geometry_khk_table_4_9_diameters`, `test_helical_gear_pinion_alone`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gear.helical-geometry.v1",
  "inputs": {
    "normalModule": "? mm",
    "helixAngle": "? rad",
    "pinionTeeth": "?",
    "gearTeeth": "?  (optional)",
    "normalPressureAngle": "20 deg  (optional; default 20 deg)"
  }
}
```

</details>

<a id="gearlewis-bending-stressv1"></a>
### 기어 이 굽힘 응력 (루이스식·속도계수) (Gear tooth bending stress, Lewis equation with velocity factor)

`gear.lewis-bending-stress.v1` · 참고용 · **golden_tested** (기준 예제로 시험함)

루이스 식에 Barth/AGMA 속도계수를 넣은 SI 형식으로 스퍼기어 이뿌리 굽힘 응력을 구하고, 주어진 허용 응력에 대한 안전율과 허용 접선력을 냅니다. AGMA 2001 정식 강도 평가가 아닌 예비 설계용 검토입니다.

```math
\sigma=\frac{K_v W_t}{b\,m\,Y},\quad K_v=\frac{3.05+V}{3.05},\ \frac{6.1+V}{6.1},\ \frac{3.56+\sqrt{V}}{3.56},\ \frac{5.56+\sqrt{V}}{5.56}\ (V\ \mathrm{in\ m/s}),\quad n=\frac{\sigma_{\mathrm{allow}}}{\sigma}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `tangentialForce` | 힘 | N | 선택 |  |
| `faceWidth` | 길이 | m | 필수 |  |
| `module` | 길이 | m | 필수 |  |
| `lewisFormFactor` | 비율 | – | 선택; 기본값 0 |  |
| `teeth` | 개수 | – | 선택; 기본값 0 |  |
| `pitchLineVelocity` | 속도 | m/s | 선택; 기본값 0 m/s |  |
| `toothProfile` | 텍스트 | – | 선택; 기본값 cut | `cast`, `cut`, `hobbed`, `shaved` |
| `allowableStress` | 응력 | Pa | 선택; 기본값 0 Pa |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `lewisFormFactor` | 비율 | – |
| `velocityFactor` | 비율 | – |
| `bendingStress` | 응력 | Pa |
| `safetyFactor` | 비율 | – |
| `allowableTangentialForce` | 힘 | N |

**가정**

- 루이스 모델: 전체 접선력이 이 하나의 끝에 작용하는 외팔보로 보며, 반경방향력에 의한 압축, 하중 분담, 이뿌리 필릿의 응력 집중은 무시합니다. Shigley도 예비 설계용 개략 추정으로만 쓰라고 합니다.
- Y는 압력각 20° 보통이의 루이스 치형계수(Shigley 표 14-2)입니다. lewisFormFactor를 직접 넣거나, teeth(12~400)를 넣으면 표를 선형 보간합니다. 헬리컬기어는 상당 잇수 z/cos³β와 치직각 모듈, 치폭을 쓰십시오.
- toothProfile로 속도계수를 고릅니다: cast(주철, 주조 치형), cut(절삭·밀링 치형, 기본값), hobbed(호빙·셰이핑 치형), shaved(셰이빙·연삭 치형). pitchLineVelocity 기본값은 0이며 이때 Kv = 1(정하중)입니다.
- allowableStress는 선택 입력으로, 예를 들어 항복 강도를 설계계수로 나눈 값이나 보정된 피로 한도(fatigue.endurance-limit.v1)를 넣습니다. AGMA 2001의 과부하·하중 분포·치수·림·수명 계수는 포함하지 않습니다.
- tangentialForce와 pitchLineVelocity는 gear.tooth-forces.v1에서 구하십시오.
- allowableStress를 주면 tangentialForce는 선택 입력입니다. 없으면 허용 접선력(Y, Kv 포함)만 계산하고, 하중이 필요한 bendingStress와 safetyFactor는 빠집니다.

**적용 조건**

- 압력각 20° 보통이 스퍼기어, 상당 잇수를 쓴 헬리컬기어
- 수명과 신뢰도가 중요하지 않은 예비 설계

**한계**

- 하중 분담 없이 이끝에 하중이 작용한다고 보며 필릿 응력 집중은 무시함
- AGMA 2001 과부하·치수·하중 분포·림·수명 계수는 포함하지 않음

**근거**

- SI 형식의 루이스 식과 Barth 및 AGMA 속도계수, Shigley 표 14-2의 루이스 치형계수를 선형 보간해 씁니다. 손으로 푼 사례로 확인했습니다.
- `SRC-SHIGLEY10-SI-CH14-01`: https://highered.mheducation.com/sites/dl/free/9814595284/1054140/Budynas_Chapter_14.pdf, 730쪽, 표 14-2; 731쪽, 식 (14-6a)~(14-6d)와 (14-8)
- `SRC-NPTEL-MD2-GEARS-L07`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_7.pdf, 2-4쪽, 7.3절, 식 (7.6)~(7.11)
- 기준 테스트: `test_lewis_allowable_force_without_load`, `test_lewis_stress_with_load`, `test_lewis_bending_by_hand`, `test_lewis_table_interpolation`, `test_lewis_form_factor_at_tabulated_teeth`, `test_lewis_form_factor_between_rows_is_linear`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gear.lewis-bending-stress.v1",
  "inputs": {
    "tangentialForce": "? N  (optional)",
    "faceWidth": "? mm",
    "module": "? mm",
    "lewisFormFactor": "0  (optional; default 0)",
    "teeth": "0  (optional; default 0)",
    "pitchLineVelocity": "0 m/s  (optional; default 0 m/s)",
    "toothProfile": "cut  (optional; default cut)",
    "allowableStress": "0 Pa  (optional; default 0 Pa)"
  }
}
```

</details>

<a id="gearplanetary-ratiov1"></a>
### 유성 기어 감속비 (윌리스 식) (Planetary gear train speed ratio (Willis equation))

`gear.planetary-ratio.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

선기어, 캐리어 위 유성기어, 내접 링기어로 된 유성 기어열의 속도비를 잇수로부터 윌리스 식 (ωs − ωc)/(ωr − ωc) = −Zr/Zs로 구합니다. 한 요소를 고정하고 한 요소로 구동하는 각 배치(예: 링 고정, 선기어 입력, 캐리어 출력: i = 1 + Zr/Zs)에 대해 출력 속도와 토크를 주거나, 두 요소의 속도로 나머지 한 요소의 속도를 구합니다. 복합(계단형) 유성기어, 동축 조건 확인, 유성기어 등간격 배치 확인도 포함합니다.

```math
\frac{\omega_s-\omega_c}{\omega_r-\omega_c}=-\frac{Z_r}{Z_s},\quad i_{s\to c}\big|_{r=0}=1+\frac{Z_r}{Z_s}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `sunTeeth` | 개수 | – | 필수 |  |
| `ringTeeth` | 개수 | – | 필수 |  |
| `planetTeeth` | 개수 | – | 선택 |  |
| `planetSunMeshTeeth` | 개수 | – | 선택 |  |
| `planetRingMeshTeeth` | 개수 | – | 선택 |  |
| `numberOfPlanets` | 개수 | – | 선택 |  |
| `fixedMember` | 텍스트 | – | 선택 | `sun`, `ring`, `carrier` |
| `inputMember` | 텍스트 | – | 선택 | `sun`, `ring`, `carrier` |
| `inputSpeed` | 각속도 | rad/s | 선택 |  |
| `inputTorque` | 토크 | N·m | 선택 |  |
| `efficiency` | 비율 | – | 선택 |  |
| `sunSpeed` | 각속도 | rad/s | 선택 |  |
| `ringSpeed` | 각속도 | rad/s | 선택 |  |
| `carrierSpeed` | 각속도 | rad/s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `basicRatio` | 비율 | – |
| `coaxialCheck` | 텍스트 | – |
| `spacingCheck` | 텍스트 | – |
| `outputMember` | 텍스트 | – |
| `speedRatio` | 비율 | – |
| `outputRotation` | 텍스트 | – |
| `outputSpeed` | 각속도 | rad/s |
| `outputTorque` | 토크 | N·m |
| `reactionTorque` | 토크 | N·m |
| `sunSpeed` | 각속도 | rad/s |
| `ringSpeed` | 각속도 | rad/s |
| `carrierSpeed` | 각속도 | rad/s |

**가정**

- sunTeeth Zs와 ringTeeth Zr(내접기어)를 줍니다. 복합 유성기어는 planetSunMeshTeeth Zp1(선기어와 맞물림)과 planetRingMeshTeeth Zp2(링기어와 맞물림)를 주며 k = Zr·Zp1/(Zs·Zp2)입니다. 단순 유성기어의 planetTeeth는 동축 확인 Zr = Zs + 2·Zp에만, numberOfPlanets n은 등간격 확인 (Zs + Zr)/n 정수(단순 유성기어)에만 씁니다.
- fixedMember(sun, ring, carrier)를 고정하고 inputMember로 구동하며, 나머지 요소가 출력입니다. 속도비 i = ω_in/ω_out은 출력이 반대로 돌면(캐리어 고정) 음수입니다.
- 대신 sunSpeed, ringSpeed, carrierSpeed 중 두 개(부호 포함, 한 회전 방향을 양으로)를 주면 차동장치처럼 나머지 하나를 구합니다.
- outputTorque = inputTorque·|i|·η이며, 전체 효율 η를 주면 반영하고 없으면 손실 없이 계산합니다. reactionTorque는 고정 요소가 받는 토크입니다.

**적용 조건**

- 선기어, 캐리어 위 유성기어, 내접 링기어로 된 1단 유성 기어열(단순 또는 복합(계단형) 유성기어)

**한계**

- 링 없이 외접 선기어 두 개로 된 기어열, 다단 기어열, 두 입력이 동시에 들어가는 차동 기어열은 두 속도 방식으로만 다룹니다
- 토크는 하나의 전체 효율로 계산하며, 기어열 안의 순환 동력은 해석하지 않습니다

**근거**

- 선기어, 유성 캐리어, 내접 링기어에 대한 윌리스 식 (ωs − ωc)/(ωr − ωc) = −k를, k = Zr/Zs(단순 유성기어) 또는 k = Zr·Zp,sun/(Zs·Zp,ring)(복합 유성기어)로 두고, 한 요소를 고정한 각 배치의 속도비나 두 속도로부터 나머지 속도를 풉니다. 핸드북 유성 기어 비율표의 내접기어 배치 형태와 같습니다: 내접기어 고정, 선기어 구동, 캐리어 종동 a = 1 + C/A(그림 10, 11), 내접기어 고정, 캐리어가 선기어 구동 F = 1 + C/B(그림 12), 복합 유성기어 형태 1 + (x·C)/(y·A)(그림 7, 8). 핸드북에는 이 표들의 풀이 예제가 없어, 시험값은 이 관계식으로 손계산했고 일관성(역방향 배치는 역수 비)을 확인했습니다. 동축 조건 Zr = Zs + 2·Zp와 등간격 조건 (Zs + Zr)/n 정수는 단순 유성기어의 일반적인 조립 확인이며 핸드북에서 가져온 것은 아닙니다.
- `SRC-MACHINERYS-HANDBOOK-32-01`: Machinery's Handbook, 32nd edition (Oberg et al., Industrial Press, 2024), 'Planetary Gearing', 'Ratios of Planetary or Epicyclic Gearing', 그림 1~24, 인쇄 쪽 2293-2295 (PDF 2307-2309쪽)
- 기준 테스트: `test_planetary_ratios_simple`, `test_planetary_compound_and_two_speed_mode`, `test_planetary_assembly_checks_and_torque`, `test_planetary_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gear.planetary-ratio.v1",
  "inputs": {
    "sunTeeth": "?",
    "ringTeeth": "?",
    "planetTeeth": "?  (optional)",
    "planetSunMeshTeeth": "?  (optional)",
    "planetRingMeshTeeth": "?  (optional)",
    "numberOfPlanets": "?  (optional)",
    "fixedMember": "sun | ring | carrier  (optional)",
    "inputMember": "sun | ring | carrier  (optional)",
    "inputSpeed": "? rpm  (optional)",
    "inputTorque": "? N·m  (optional)",
    "efficiency": "?  (optional)",
    "sunSpeed": "? rpm  (optional)",
    "ringSpeed": "? rpm  (optional)",
    "carrierSpeed": "? rpm  (optional)"
  }
}
```

</details>

<a id="gearspur-contact-stressv1"></a>
### 스퍼기어 치면 접촉 응력 (헤르츠) (Spur gear Hertzian contact stress at the pitch point)

`gear.spur-contact-stress.v1` · 참고용 · **source_verified** (인용한 출처와 식을 대조함)

접선력, 치폭, 피치원 지름, 압력각, 두 재료의 탄성 상수로부터 외접 스퍼기어 쌍의 피치점 헤르츠 접촉(피팅) 응력을 구하며, 속도계수와 면 피로 강도에 대한 안전율은 선택입니다.

```math
C_p=\left[\frac{1}{\pi\left(\frac{1-\nu_1^2}{E_1}+\frac{1-\nu_2^2}{E_2}\right)}\right]^{1/2},\quad r_{1,2}=\frac{d_{1,2}\sin\alpha}{2},\quad \sigma_c=C_p\left[\frac{K_v W_t}{b\cos\alpha}\left(\frac{1}{r_1}+\frac{1}{r_2}\right)\right]^{1/2},\quad n=\left(\frac{S_c}{\sigma_c}\right)^2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `tangentialForce` | 힘 | N | 필수 |  |
| `faceWidth` | 길이 | m | 필수 |  |
| `pinionPitchDiameter` | 길이 | m | 필수 |  |
| `gearPitchDiameter` | 길이 | m | 필수 |  |
| `pinionElasticModulus` | 응력 | Pa | 필수 |  |
| `pinionPoissonRatio` | 비율 | – | 필수 |  |
| `gearElasticModulus` | 응력 | Pa | 선택 |  |
| `gearPoissonRatio` | 비율 | – | 선택 |  |
| `pressureAngle` | 각도 | rad | 선택; 기본값 20 deg |  |
| `velocityFactor` | 비율 | – | 선택; 기본값 1 |  |
| `surfaceEnduranceStrength` | 응력 | Pa | 선택; 기본값 0 Pa |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `pinionCurvatureRadius` | 길이 | m |
| `gearCurvatureRadius` | 길이 | m |
| `contactStress` | 응력 | Pa |
| `stressSafetyFactor` | 비율 | – |
| `loadSafetyFactor` | 비율 | – |

**가정**

- 피치점에서 인벌류트 곡률 반지름을 갖는 두 원통의 헤르츠 선접촉으로 보며(피팅이 주로 시작되는 위치), 전체 하중이 한 쌍의 이에 걸리고 미끄럼은 무시합니다. Shigley 식 14-14 형태이며 압축 응력의 크기를 양수로 표시합니다.
- 외접 스퍼기어 전용입니다. 헬리컬기어 쌍에는 이 단순식이 정확하지 않으므로 축직각 값을 넣어 개략 참고로만 쓰십시오.
- AGMA 2001의 전체 계수(과부하, 치수, 하중 분포, 표면 상태, 형상계수 I, 수명, 신뢰도)는 포함하지 않으며, velocityFactor(기본 1)에 gear.lewis-bending-stress.v1의 Kv를 넣을 수 있습니다.
- gearElasticModulus와 gearPoissonRatio를 생략하면 피니언 값(같은 재료)을 씁니다. 강-강 조합(E ≈ 207 GPa, ν ≈ 0.3)은 Cp ≈ 190 √MPa입니다.
- surfaceEnduranceStrength는 선택 입력입니다. 응력은 하중의 제곱근에 비례하므로 하중 기준 안전율은 (Sc/σc)², 응력 기준 안전율은 Sc/σc이며, 어느 쪽으로 비교하는지 밝히십시오.

**적용 조건**

- 외접 스퍼기어, 피치점 접촉
- 선형 탄성 재료

**한계**

- 속도계수 외의 AGMA 2001 계수는 포함하지 않음
- 헬리컬기어에는 정확하지 않으며 미끄럼과 윤활 영향은 무시함

**근거**

- 피치점 곡률 반지름의 헤르츠 접촉에 AGMA 탄성계수를 쓰며, Shigley 예제 14-3(강 피니언과 주철 기어, Cp = 150 927 √Pa, σc = 511.5 MPa, 하중 기준 안전율 1.28)을 재현합니다.
- `SRC-SHIGLEY10-SI-CH14-01`: https://highered.mheducation.com/sites/dl/free/9814595284/1054140/Budynas_Chapter_14.pdf, 736쪽, 식 (14-11)~(14-14); 736-737쪽, 예제 14-3
- 기준 테스트: `test_contact_stress_shigley_example_14_3`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gear.spur-contact-stress.v1",
  "inputs": {
    "tangentialForce": "? N",
    "faceWidth": "? mm",
    "pinionPitchDiameter": "? mm",
    "gearPitchDiameter": "? mm",
    "pinionElasticModulus": "? MPa",
    "pinionPoissonRatio": "?",
    "gearElasticModulus": "? MPa  (optional)",
    "gearPoissonRatio": "?  (optional)",
    "pressureAngle": "20 deg  (optional; default 20 deg)",
    "velocityFactor": "1  (optional; default 1)",
    "surfaceEnduranceStrength": "0 Pa  (optional; default 0 Pa)"
  }
}
```

</details>

<a id="gearspur-geometryv1"></a>
### 스퍼기어 치수: 피치원 지름·이끝원·중심거리 (모듈·잇수) (Spur gear geometry from module and tooth counts)

`gear.spur-geometry.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

모듈과 잇수로부터 표준 보통이(전위 없는) 외접 스퍼기어 쌍의 피치원·이끝원·이뿌리원·기초원 지름, 이끝 높이, 이뿌리 높이, 원주 피치와 법선 피치, 표준 중심거리, 기어비, 물림률을 구합니다.

```math
d=mz,\quad d_a=d+2m,\quad d_f=d-2.5m,\quad d_b=d\cos\alpha,\quad a=\frac{m(z_1+z_2)}{2},\quad p=\pi m,\quad p_b=\pi m\cos\alpha,\quad \varepsilon_\alpha=\frac{\sqrt{r_{a1}^2-r_{b1}^2}+\sqrt{r_{a2}^2-r_{b2}^2}-a\sin\alpha}{p_b}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `module` | 길이 | m | 필수 |  |
| `pinionTeeth` | 개수 | – | 필수 |  |
| `gearTeeth` | 개수 | – | 선택 |  |
| `pressureAngle` | 각도 | rad | 선택; 기본값 20 deg |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `pinionPitchDiameter` | 길이 | m |
| `gearPitchDiameter` | 길이 | m |
| `addendum` | 길이 | m |
| `dedendum` | 길이 | m |
| `wholeDepth` | 길이 | m |
| `clearance` | 길이 | m |
| `pinionTipDiameter` | 길이 | m |
| `gearTipDiameter` | 길이 | m |
| `pinionRootDiameter` | 길이 | m |
| `gearRootDiameter` | 길이 | m |
| `pinionBaseDiameter` | 길이 | m |
| `gearBaseDiameter` | 길이 | m |
| `circularPitch` | 길이 | m |
| `basePitch` | 길이 | m |
| `centreDistance` | 길이 | m |
| `gearRatio` | 비율 | – |
| `contactRatio` | 비율 | – |
| `interference` | 텍스트 | – |

**가정**

- 전위 없는 표준 보통이 인벌류트 치형: 이끝 높이 1·m, 이뿌리 높이 1.25·m, 전체 이 높이 2.25·m, 이끝 틈새 0.25·m(ISO/JIS 기준 랙). 낮은이와 전위 기어는 값이 다르므로, 실제 이끝원 지름과 중심거리를 넣어 gear.contact-ratio.v1을 쓰십시오.
- 표준 중심거리의 외접 기어쌍으로 보므로 물림 압력각은 기준 압력각(기본 20°)과 같습니다.
- 물림률은 이론 이끝원으로 구한 정면 물림률이며, 이끝 모따기와 이끝 수정은 이를 낮춥니다. 물림률은 1보다 커야 하고, 조용하고 하중 분담이 좋은 기어는 보통 약 1.5를 목표로 합니다.
- interference는 상대 기어의 이끝원이 작용선의 접점(기초원 접점)을 넘어가는 경우(인벌류트 간섭, 압력각 20°에서 잇수가 약 17개 미만인 피니언에서 흔함)를 표시합니다. 공구에 의한 언더컷은 따로 검토하지 않습니다.
- 랙과 피니언은 rack-pinion.drive.v2를, 헬리컬기어는 gear.helical-geometry.v1을 쓰십시오.
- gearTeeth는 선택 입력입니다. 없으면 피니언 하나의 치수만 구하고, 쌍에 관한 값(상대 기어 지름, 중심거리, 기어비, 물림률, 간섭)은 나오지 않습니다.

**적용 조건**

- 표준 보통이, 전위 없는 외접 인벌류트 스퍼기어
- 표준 중심거리

**한계**

- 전위, 낮은이, 내접 기어는 다루지 않음
- 물림률에 이끝 모따기와 이끝 수정을 반영하지 않음

**근거**

- 표준 보통이 스퍼기어 관계식이며, KHK 표 4.1(m = 3, z = 12/24)과 NPTEL 4강 예제 1의 풀이 II(m = 2.5, z = 16/40, 물림률 1.607 포함)를 재현합니다.
- `SRC-KHK-GTR-DIMENSIONS-01`: https://khkgears.net/new/gear_knowledge/gear_technical_reference/calculation_gear_dimensions.html, 4.1절 (1), 표 4.1
- `SRC-KHK-GTR-INVOLUTE-01`: https://khkgears.net/new/gear_knowledge/gear_technical_reference/involute_gear_profile.html, 3.3절, 식 (3.4)와 (3.5)
- `SRC-NPTEL-MD2-GEARS-L03`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_3.pdf, 3쪽, 표 3.1(표준 치형 방식)
- `SRC-NPTEL-MD2-GEARS-L04`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_4.pdf, 1-6쪽, 예제 1, 풀이 I과 II
- `SRC-NPTEL-MD2-GEARS-L02`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_2.pdf, 14쪽, 식 (2.13)과 (2.14); 12-13쪽, 식 (2.6)과 (2.7)
- 기준 테스트: `test_spur_geometry_khk_table_4_1`, `test_spur_geometry_nptel_lecture_4_solution_2`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gear.spur-geometry.v1",
  "inputs": {
    "module": "? mm",
    "pinionTeeth": "?",
    "gearTeeth": "?  (optional)",
    "pressureAngle": "20 deg  (optional; default 20 deg)"
  }
}
```

</details>

<a id="gearstraight-bevel-geometryv1"></a>
### 직선 베벨기어 피치 원추각·원추거리·치면 하중 (Straight bevel gear cone angles, cone distance and tooth forces)

`gear.straight-bevel-geometry.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

임의 축각(기본 90°)의 직선 베벨기어 쌍의 피치원 지름, 피치 원추각, 원추 거리, 상당 잇수, 권장 최대 치폭을 구하고, 피니언 토크와 치폭이 주어지면 치폭 중앙에서 피니언과 기어의 접선력, 반경방향력, 축방향력을 구합니다.

```math
d=mz,\quad \tan\delta_2=\frac{\sin\Sigma}{z_1/z_2+\cos\Sigma},\quad \delta_1=\Sigma-\delta_2,\quad R=\frac{d_2}{2\sin\delta_2},\quad z_v=\frac{z}{\cos\delta},\quad d_{m1}=d_1-b\sin\delta_1,\quad F_t=\frac{2T_1}{d_{m1}},\quad F_{r}=F_t\tan\alpha\cos\delta,\quad F_{a}=F_t\tan\alpha\sin\delta
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `module` | 길이 | m | 필수 |  |
| `pinionTeeth` | 개수 | – | 필수 |  |
| `gearTeeth` | 개수 | – | 필수 |  |
| `shaftAngle` | 각도 | rad | 선택; 기본값 90 deg |  |
| `pressureAngle` | 각도 | rad | 선택; 기본값 20 deg |  |
| `faceWidth` | 길이 | m | 선택; 기본값 0 m |  |
| `pinionTorque` | 토크 | N·m | 선택; 기본값 0 N·m |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `pinionPitchDiameter` | 길이 | m |
| `gearPitchDiameter` | 길이 | m |
| `pinionPitchConeAngle` | 각도 | rad |
| `gearPitchConeAngle` | 각도 | rad |
| `coneDistance` | 길이 | m |
| `maximumFaceWidth` | 길이 | m |
| `pinionVirtualTeeth` | 개수 | – |
| `gearVirtualTeeth` | 개수 | – |
| `gearRatio` | 비율 | – |
| `pinionMeanDiameter` | 길이 | m |
| `tangentialForce` | 힘 | N |
| `pinionRadialForce` | 힘 | N |
| `pinionAxialForce` | 힘 | N |
| `gearRadialForce` | 힘 | N |
| `gearAxialForce` | 힘 | N |

**가정**

- 축이 교차하는 직선 베벨기어이며, 모듈과 피치원 지름은 바깥쪽(대단부) 기준입니다. 축각 90°이면 tan δ₁ = z₁/z₂, tan δ₂ = z₂/z₁입니다.
- 치폭은 R/3과 10·m 중 작은 값을 넘지 않아야 합니다(maximumFaceWidth). 베벨기어의 이끝·이뿌리 높이는 서로 다르며(글리슨 방식) 여기서 계산하지 않습니다.
- 치면 하중은 평균(치폭 중앙) 지름에 작용하고 치폭 방향으로 균일하다고 보며, 물림 마찰은 무시합니다. 축각 90° 쌍에서는 피니언의 축방향력이 기어의 반경방향력과 같고, 그 반대도 같습니다.
- pinionTorque는 선택 입력(기본 0, 이때 힘은 0)이며, 넣으면 faceWidth가 필요합니다. 스파이럴 베벨과 하이포이드 기어는 다른 하중식이 필요합니다.
- 상당 잇수 z/cos δ는 베벨기어의 루이스 치형계수를 읽을 때 씁니다(gear.lewis-bending-stress.v1).

**적용 조건**

- 축이 교차하는 직선 베벨기어
- 치수는 대단부 기준, 하중은 치폭 중앙 기준

**한계**

- 글리슨 방식의 서로 다른 이끝 높이, 이끝각, 이뿌리각은 계산하지 않음
- 스파이럴 베벨과 하이포이드 기어는 다루지 않음

**근거**

- 잇수와 축각으로 피치 원추각을, 그리고 원추 거리, 상당 잇수, 평균 지름, 치폭 중앙 치면 하중을 구하며, KHK 표 4.16(z = 20/40, m = 3: 26.56505°, 63.43495°, R = 67.08204 mm)과 NPTEL 14강 문제 1(축각 60°)과 문제 2(축각 90°)를 재현합니다.
- `SRC-KHK-GTR-DIMENSIONS-01`: https://khkgears.net/new/gear_knowledge/gear_technical_reference/calculation_gear_dimensions.html, 4.4절 (1), 표 4.16
- `SRC-NPTEL-MD2-GEARS-L13`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_13.pdf, 3쪽, 식 (13.1)과 (13.2); 4쪽, 식 (13.3)과 (13.4); 8쪽, 식 (13.5)~(13.10)
- `SRC-NPTEL-MD2-GEARS-L14`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_14.pdf, 1-2쪽, 문제 1; 3-4쪽, 문제 2
- `SRC-KHK-GTR-FORCES-01`: https://khkgears.net/new/gear_knowledge/gear_technical_reference/gear_forces.html, 12.2절
- 기준 테스트: `test_bevel_khk_table_4_16`, `test_bevel_nptel_problem_1_sixty_degrees`, `test_bevel_nptel_problem_2_forces`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gear.straight-bevel-geometry.v1",
  "inputs": {
    "module": "? mm",
    "pinionTeeth": "?",
    "gearTeeth": "?",
    "shaftAngle": "90 deg  (optional; default 90 deg)",
    "pressureAngle": "20 deg  (optional; default 20 deg)",
    "faceWidth": "0 m  (optional; default 0 m)",
    "pinionTorque": "0 N·m  (optional; default 0 N·m)"
  }
}
```

</details>

<a id="geartooth-forcesv1"></a>
### 스퍼·헬리컬기어 치면 하중 (접선·반경·축방향) (Spur and helical gear tooth forces)

`gear.tooth-forces.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

전달 토크(또는 동력과 회전속도)로부터 스퍼기어나 헬리컬기어의 피치원에서 접선력, 반경방향력, 축방향력, 전체 법선력과 피치원 속도를 구합니다. 축과 베어링 하중이며, 루이스 굽힘 응력과 접촉 응력 검토의 입력입니다.

```math
F_t=\frac{2T}{d}=\frac{P}{v},\quad \tan\alpha_t=\frac{\tan\alpha_n}{\cos\beta},\quad F_r=F_t\tan\alpha_t,\quad F_a=F_t\tan\beta,\quad F_n=\frac{F_t}{\cos\alpha_n\cos\beta},\quad v=\frac{\omega d}{2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `pitchDiameter` | 길이 | m | 필수 |  |
| `torque` | 토크 | N·m | 선택 |  |
| `power` | 동력 | W | 선택 |  |
| `angularSpeed` | 각속도 | rad/s | 선택 |  |
| `normalPressureAngle` | 각도 | rad | 선택; 기본값 20 deg |  |
| `helixAngle` | 각도 | rad | 선택; 기본값 0 rad |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `torque` | 토크 | N·m |
| `power` | 동력 | W |
| `pitchLineVelocity` | 속도 | m/s |
| `transversePressureAngle` | 각도 | rad |
| `tangentialForce` | 힘 | N |
| `radialForce` | 힘 | N |
| `axialForce` | 힘 | N |
| `normalForce` | 힘 | N |

**가정**

- 전체 하중이 치폭 중앙면의 피치점에 작용한다고 보며, 물림부 마찰과 동력 손실은 무시하므로 두 기어에는 크기가 같고 방향이 반대인 힘이 걸립니다.
- 스퍼기어는 helixAngle을 0으로 두면 축방향력이 0이 되고 normalPressureAngle은 그냥 압력각입니다. 헬리컬기어는 비틀림각과 치직각 압력각(기본 20°)을 넣고, pitchDiameter에는 축직각 피치원 지름 z·mn/cos β(gear.helical-geometry.v1 결과)를 넣습니다.
- torque를 주거나, power를 angularSpeed와 함께 주세요. torque와 angularSpeed를 모두 주면 동력도 함께 보여 줍니다. 회전 속도가 없으면 피치원 속도와 동력은 빼고 보여 줍니다.
- 축방향력의 방향은 비틀림 방향과 회전 방향에 따라 달라지므로, 어느 베어링이 스러스트를 받을지 정하기 전에 그림으로 확인하십시오.
- 베벨기어는 gear.straight-bevel-geometry.v1을, 웜기어는 gear.worm-geometry-efficiency.v1을 쓰십시오.

**적용 조건**

- 스퍼기어와 평행축 헬리컬기어
- 일정 토크, 피치점에 작용하는 하중

**한계**

- 물림부 마찰과 동하중은 포함하지 않음
- 힘의 방향은 비틀림 방향과 회전 방향에 따라 다르며 크기만 제공함

**근거**

- 전달 토크로부터 피치점의 힘 성분을 구하며, NPTEL 12강 문제 1(75 kW, 740 rpm, z = 19, mn = 10 mm, β = 23°: Ft ≈ 9375 N, Fr ≈ 3706 N, Fa ≈ 3980 N, Fn ≈ 10838 N, 출처는 피치원 속도를 8 m/s로 반올림)을 재현합니다.
- `SRC-NPTEL-MD2-GEARS-L07`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_7.pdf, 1-2쪽, 식 (7.1)~(7.5)
- `SRC-NPTEL-MD2-GEARS-L12`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_12.pdf, 2쪽, 문제 1 풀이
- `SRC-KHK-GTR-FORCES-01`: https://khkgears.net/new/gear_knowledge/gear_technical_reference/gear_forces.html, 12.1절
- 기준 테스트: `test_tooth_forces_nptel_helical_problem_1`, `test_tooth_forces_spur`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gear.tooth-forces.v1",
  "inputs": {
    "pitchDiameter": "? mm",
    "torque": "? N·m  (optional)",
    "power": "? W  (optional)",
    "angularSpeed": "? rpm  (optional)",
    "normalPressureAngle": "20 deg  (optional; default 20 deg)",
    "helixAngle": "0 rad  (optional; default 0 rad)"
  }
}
```

</details>

<a id="geartrain-ratiov1"></a>
### 기어열 감속비·출력 속도·토크 (잇수) (Gear train ratio, output speed and torque from tooth counts)

`gear.train-ratio.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

구동 기어와 피동 기어의 잇수로 최대 3단 외접 물림의 단순·복합 기어열 전체 속도비를 구하고, 출력 회전속도, 물림 손실을 뺀 출력 토크, 출력 회전 방향을 냅니다.

```math
i=\prod_{k}\frac{z_{\mathrm{driven},k}}{z_{\mathrm{driver},k}}=\frac{n_{\mathrm{in}}}{n_{\mathrm{out}}},\quad T_{\mathrm{out}}=T_{\mathrm{in}}\,i\,\eta^{k}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `stage1DriverTeeth` | 개수 | – | 필수 |  |
| `stage1DrivenTeeth` | 개수 | – | 필수 |  |
| `stage2DriverTeeth` | 개수 | – | 선택; 기본값 0 |  |
| `stage2DrivenTeeth` | 개수 | – | 선택; 기본값 0 |  |
| `stage3DriverTeeth` | 개수 | – | 선택; 기본값 0 |  |
| `stage3DrivenTeeth` | 개수 | – | 선택; 기본값 0 |  |
| `inputSpeed` | 각속도 | rad/s | 선택 |  |
| `inputTorque` | 토크 | N·m | 선택 |  |
| `stageEfficiency` | 비율 | – | 선택; 기본값 1 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `overallRatio` | 비율 | – |
| `stageCount` | 개수 | – |
| `overallEfficiency` | 비율 | – |
| `outputSpeed` | 각속도 | rad/s |
| `outputTorque` | 토크 | N·m |
| `outputRotation` | 텍스트 | – |

**가정**

- 각 단은 구동 기어와 피동 기어의 외접 물림 하나이며, 복합 기어열에서는 앞 단의 피동 기어와 다음 단의 구동 기어가 같은 축에 있습니다. 단은 순서대로 채우고 쓰지 않는 단은 0으로 두십시오.
- 중간 기어(아이들 기어)는 잇수가 상쇄되어 속도비를 바꾸지 않으므로 잇수에서 빼되, 중간 기어 하나마다 출력 회전 방향이 다시 바뀝니다. 내접(링) 기어는 회전 방향을 유지합니다. 유성 기어열은 다루지 않습니다.
- stageEfficiency(기본 1)는 단마다 한 번씩 곱하며, 기어 제조사나 편람 값을 쓰십시오.
- inputSpeed와 inputTorque는 선택 입력이며, outputSpeed와 outputTorque는 준 입력에 해당하는 것만 보여 줍니다. 감속비를 알 때 환산 관성과 모터 쪽 토크는 gearbox.kinematics.v1로 이어서 구하세요.

**적용 조건**

- 외접 스퍼·헬리컬 물림의 단순 및 복합 기어열
- 최대 3단

**한계**

- 유성 기어열은 다루지 않음
- 물림 효율은 모든 단에 같은 값을 씀

**근거**

- 단별 피동/구동 잇수비를 곱하며, KHK 표 2.1(10/24와 12/30, 전체 속도비 6, 1200 rpm에서 200 rpm, 출력이 입력과 같은 방향)을 재현합니다.
- `SRC-KHK-GTR-TRAINS-01`: https://khkgears.net/new/gear_knowledge/gear_technical_reference/gear-trains.html, 2.1절과 2.2절, 식 (2.1), (2.3), (2.4), 표 2.1
- 기준 테스트: `test_gear_train_khk_table_2_1`, `test_gear_train_single_stage`, `test_speed_outputs_are_left_out_without_a_speed`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gear.train-ratio.v1",
  "inputs": {
    "stage1DriverTeeth": "?",
    "stage1DrivenTeeth": "?",
    "stage2DriverTeeth": "0  (optional; default 0)",
    "stage2DrivenTeeth": "0  (optional; default 0)",
    "stage3DriverTeeth": "0  (optional; default 0)",
    "stage3DrivenTeeth": "0  (optional; default 0)",
    "inputSpeed": "? rpm  (optional)",
    "inputTorque": "? N·m  (optional)",
    "stageEfficiency": "1  (optional; default 1)"
  }
}
```

</details>

<a id="gearworm-geometry-efficiencyv1"></a>
### 웜기어 치수·효율·자립 조건 (Worm gear geometry, efficiency and self-locking)

`gear.worm-geometry-efficiency.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

축방향 모듈 방식 원통 웜 기어쌍의 웜휠 피치원 지름, 중심거리, 축방향 피치, 리드, 리드각, 감속비, 미끄럼 속도를 구하고, 웜 구동 시 물림 효율과 마찰계수에 따른 자립 조건(역구동 불가) 여부를 검토합니다.

```math
p_x=\pi m_x,\quad L=z_1p_x,\quad \tan\gamma=\frac{L}{\pi d_1},\quad d_2=z_2m_x,\quad a=\frac{d_1+d_2}{2},\quad \eta=\frac{\cos\alpha_n-\mu\tan\gamma}{\cos\alpha_n+\mu\cot\gamma},\quad \mathrm{self\text{-}locking\ if}\ \mu\ge\cos\alpha_n\tan\gamma
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `axialModule` | 길이 | m | 선택 |  |
| `wormStarts` | 개수 | – | 선택 |  |
| `wheelTeeth` | 개수 | – | 선택 |  |
| `wormPitchDiameter` | 길이 | m | 선택 |  |
| `leadAngle` | 각도 | rad | 선택 |  |
| `frictionCoefficient` | 비율 | – | 선택 |  |
| `pressureAngle` | 각도 | rad | 선택; 기본값 20 deg |  |
| `pressureAnglePlane` | 텍스트 | – | 선택; 기본값 normal | `normal`, `axial` |
| `wormSpeed` | 각속도 | rad/s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `wheelPitchDiameter` | 길이 | m |
| `centreDistance` | 길이 | m |
| `axialPitch` | 길이 | m |
| `lead` | 길이 | m |
| `wormPitchDiameter` | 길이 | m |
| `leadAngle` | 각도 | rad |
| `normalPressureAngle` | 각도 | rad |
| `gearRatio` | 비율 | – |
| `efficiency` | 비율 | – |
| `selfLockingFrictionLimit` | 비율 | – |
| `selfLocking` | 텍스트 | – |
| `slidingVelocity` | 속도 | m/s |
| `wheelSpeed` | 각속도 | rad/s |

**가정**

- 축각 90°의 원통 웜이며 축방향 모듈 방식: 웜의 축방향 피치는 웜휠의 원주 피치와 같고, 웜휠의 비틀림각은 웜의 리드각과 같습니다. 웜 피치원 지름은 줄수와 무관하게 정하는 값입니다.
- pressureAngle(기본 20°)은 치직각 압력각입니다. 주어진 각이 축방향 단면 값이면 pressureAnglePlane을 axial로 두십시오. tan αn = tan αx·cos γ로 환산합니다.
- 효율은 웜이 구동할 때의 물림 효율만이며, 베어링·시일·교반 손실로 전체 효율은 더 낮습니다. 마찰계수는 미끄럼 속도와 재료에 따라 달라지므로(NPTEL 예제에서 침탄 경화강 웜과 인청동 웜휠, 7.8 m/s일 때 약 0.024) slidingVelocity에서 마찰 선도를 읽어 넣으십시오.
- 자립은 정지 마찰 상태에서 웜휠이 웜을 돌릴 수 없다는 뜻입니다. 진동이나 운전 중 낮아진 마찰로 명목상 자립하는 구동부도 밀려 돌 수 있으므로, 호이스트나 안전 하중의 브레이크로 이것만 믿지 마십시오.
- wormSpeed는 선택 입력입니다. 주면 미끄럼 속도와 휠 회전수를 보여 주고, 없으면 빼고 보여 줍니다. 휠 강도와 열 정격은 검토하지 않습니다.
- wormPitchDiameter와 leadAngle 중 정확히 하나만 입력한다. wormPitchDiameter를 주면 리드각을 구하는 데 axialModule과 wormStarts가 필요하다. leadAngle을 주면 효율과 자립 조건은 리드각과 frictionCoefficient만으로 구하며, axialModule과 wormStarts를 더하면 리드와 웜 피치원 지름 d₁ = L/(π·tan γ)를, wheelTeeth를 더하면 웜휠 지름·감속비·중심거리·웜휠 회전수를 함께 구한다.
- frictionCoefficient는 선택 입력입니다. 없으면 치수, selfLockingFrictionLimit, slidingVelocity(마찰 선도에서 μ를 읽을 때 사용)를 계산하고, μ가 필요한 efficiency와 selfLocking은 빠집니다.

**적용 조건**

- 축각 90°의 원통 웜과 웜휠
- 웜 구동, 정상 운전

**한계**

- 베어링·시일·교반 손실은 포함하지 않음
- 마찰계수는 미끄럼 속도에서의 자료로 읽어 넣어야 함

**근거**

- 축방향 모듈 방식의 웜 리드, 리드각, 중심거리, 웜 구동 시 물림 효율과 자립 마찰 한계를 구하며, NPTEL 16강 문제 1(리드 25.12 mm, 리드각 9.09°, 미끄럼 속도 7.82 m/s, 효율 0.859; 출처에 인쇄된 중심거리 79 mm는 0.5·(50 + 128) = 89 mm의 계산 착오)과 KHK 표 4.23의 리드각과 중심거리를 재현합니다.
- `SRC-NPTEL-MD2-GEARS-L16`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_16.pdf, 2-3쪽, 문제 1 (a)와 (b); 7쪽, 효율
- `SRC-NPTEL-MD2-GEARS-L15`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_15.pdf, 4쪽, 식 (15.7); 12쪽, 식 (15.21)
- `SRC-KHK-GTR-DIMENSIONS-01`: https://khkgears.net/new/gear_knowledge/gear_technical_reference/calculation_gear_dimensions.html, 4.6절 (1), 표 4.23; 4.6절 (4), 식 (4.27)
- 기준 테스트: `test_worm_geometry_without_friction`, `test_worm_efficiency_with_friction`, `test_worm_nptel_lecture_16_problem_1`, `test_worm_khk_table_4_23_and_self_locking`, `test_worm_efficiency_from_lead_angle_only`, `test_worm_lead_angle_with_geometry_matches_pitch_diameter_path`, `test_speed_outputs_are_left_out_without_a_speed`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gear.worm-geometry-efficiency.v1",
  "inputs": {
    "axialModule": "? mm  (optional)",
    "wormStarts": "?  (optional)",
    "wheelTeeth": "?  (optional)",
    "wormPitchDiameter": "? mm  (optional)",
    "leadAngle": "? rad  (optional)",
    "frictionCoefficient": "?  (optional)",
    "pressureAngle": "20 deg  (optional; default 20 deg)",
    "pressureAnglePlane": "normal  (optional; default normal)",
    "wormSpeed": "? rpm  (optional)"
  }
}
```

</details>
