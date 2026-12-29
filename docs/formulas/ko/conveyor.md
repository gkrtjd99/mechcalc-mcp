# 컨베이어

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../conveyor.md)

- [컨베이어 저항력·관성력·구동 토크](#conveyordrive-loadv2)

<a id="conveyordrive-loadv2"></a>
### 컨베이어 저항력·관성력·구동 토크 (Conveyor resisting force, inertial force and drive torque)

`conveyor.drive-load.v2` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

정속 저항력과 가속 관성력을 분리하고 서보 부하 토크에는 저항 성분만 포함합니다.

```math
F_r=\mu mg\cos\theta+mg\sin\theta+F_{\mathrm{ext}},\quad F_i=ma,\quad T_L=F_rr/\eta
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `totalMass` | 질량 | kg | 필수 |  |
| `acceleration` | 가속도 | m/s² | 선택 |  |
| `accelerationTime` | 시간 | s | 선택 |  |
| `frictionCoefficient` | 비율 | – | 선택 |  |
| `incline` | 각도 | rad | 선택; 기본값 0 rad |  |
| `externalResistance` | 힘 | N | 선택; 기본값 0 N |  |
| `driveRadius` | 길이 | m | 선택 |  |
| `speed` | 속도 | m/s | 선택 |  |
| `efficiency` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `acceleration` | 가속도 | m/s² |
| `resistingForce` | 힘 | N |
| `inertialForce` | 힘 | N |
| `maximumForce` | 힘 | N |
| `loadTorque` | 토크 | N·m |
| `loadPower` | 동력 | W |

**가정**

- 정방향으로 수평 또는 오르막 이동하는 구간에서 질량과 마찰계수를 사용합니다. 경사각은 0~90°, 속도와 외부 저항은 0 이상입니다.
- 가속 성분은 서보 환산 관성과 각가속도에서 한 번만 계산합니다. maximumForce는 입력된 가속도의 순간 힘이며 전체 주기의 최대값이 아닙니다.
- 내리막 회생, 역방향 운동, 벨트·풀리의 별도 회전 관성 및 기계별 마찰과 효율은 별도 평가합니다.
- 힘만 필요하면 driveRadius, speed, efficiency는 선택 입력입니다. loadTorque에는 driveRadius와 efficiency가, loadPower에는 speed와 efficiency가 필요하며, 없으면 각각 생략합니다.
- acceleration 대신 accelerationTime을 speed와 함께 줄 수 있습니다. 정지에서 컨베이어 속도까지 일정하게 가속한다고 보고 a = v/t로 구해 acceleration으로 보여 줍니다. 이렇게 쓴 speed에는 efficiency가 필요 없으며, 이때 loadPower는 efficiency를 줄 때만 보여 줍니다.
- frictionCoefficient는 컨베이어가 수직으로 들어 올리는 경우(경사 90°)가 아니면 필요합니다. 수직일 때는 벨트가 수직 하중을 받지 않습니다. externalResistance는 기본값 0(스크레이퍼, 공정력 등 외력 없음)입니다.
- acceleration과 accelerationTime이 모두 없으면 컨베이어가 등속으로 움직인다고 보고 가속도를 0으로 둡니다. 따라서 inertialForce는 0이고 maximumForce는 resistingForce와 같습니다. incline의 기본값은 0(수평 컨베이어)입니다.

**적용 조건**

- 집중 이동 질량, 수평 전진 또는 오르막 운동
- 유효 구동 반지름을 알고 있는 경우
- 쿨롱 저항 모델

**한계**

- 역방향 이동과 내리막 회생은 모델링하지 않음
- 벨트 처짐, 전동체 손실, 기동 시 정지 마찰, 분포 동역학은 카탈로그 또는 실측 보정이 필요함

**근거**

- 마찰, 경사 저항, 외부 저항, 가속에 대한 힘의 평형. 부하 토크에는 저항력 성분만 포함함.
- `SRC-MOTOR-01`: https://qa.orientalmotor.com/motor-sizing/beltConveyor-sizing.html, 수평·경사 시 힘, 부하 토크, 가속
- `SRC-CONVEYOR-02`: 유효 장력과 컨베이어 사용 계수 적용 절차
- 기준 테스트: `test_conveyor_constant_speed_horizontal`, `test_conveyor_with_acceleration_and_incline`, `test_conveyor_acceleration_from_speed_and_time`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "conveyor.drive-load.v2",
  "inputs": {
    "totalMass": "? kg",
    "acceleration": "? m/s²  (optional)",
    "accelerationTime": "? s  (optional)",
    "frictionCoefficient": "?  (optional)",
    "incline": "0 rad  (optional; default 0 rad)",
    "externalResistance": "0 N  (optional; default 0 N)",
    "driveRadius": "? mm  (optional)",
    "speed": "? m/s  (optional)",
    "efficiency": "?  (optional)"
  }
}
```

</details>
