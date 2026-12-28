# 타이밍 벨트

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../belt.md)

- [타이밍 벨트축 저항 토크와 운동학](#beltpulley-drivev2)

<a id="beltpulley-drivev2"></a>
### 타이밍 벨트축 저항 토크와 운동학 (Timing belt axis resisting torque and kinematics)

`belt.pulley-drive.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

저항력만 부하 토크로 변환하고 질량 가속 성분은 환산 관성 계산에 남깁니다.

```math
r_p=\frac{pz}{2\pi},\quad T_L=\frac{F_rr_p}{\eta},\quad \omega=\frac{v}{r_p},\quad \alpha=\frac{a}{r_p}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `resistingForce` | 힘 | N | 필수 |  |
| `linearSpeed` | 속도 | m/s | 필수 |  |
| `linearAcceleration` | 가속도 | m/s² | 필수 |  |
| `beltPitch` | 길이 | m | 필수 |  |
| `pulleyTeeth` | 개수 | – | 필수 |  |
| `efficiency` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `pitchRadius` | 길이 | m |
| `pulleyLoadTorque` | 토크 | N·m |
| `pulleyAngularSpeed` | 각속도 | rad/s |
| `pulleyAngularAcceleration` | 각가속도 | rad/s² |

**적용 조건**

- 벨트 미끄럼 없음
- 유효 피치 반지름을 알고 있는 경우

**한계**

- 벨트 치형 강도와 최소 맞물림 수는 카탈로그로 별도 확인 필요
- 음의 부하(역구동)도 효율로 나눔. 모터 선정에는 보수적이지만 회생 토크를 과대평가하므로 회생·제동 에너지 계산에는 쓰지 않음

**근거**

- 접선 방향 부하 토크 T = F r / η와 운동학 관계 v = rω.
- `SRC-MOTOR-01`: 풀리·벨트 구동의 부하 토크 계산
- 기준 테스트: `servo-no-double-count`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "belt.pulley-drive.v2",
  "inputs": {
    "resistingForce": "? N",
    "linearSpeed": "? m/s",
    "linearAcceleration": "? m/s²",
    "beltPitch": "? mm",
    "pulleyTeeth": "?",
    "efficiency": "?"
  }
}
```

</details>
