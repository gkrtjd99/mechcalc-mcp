# 공식 레퍼런스

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[English](../README.md)

44개 분야, 공식 262개입니다. 공식마다 무엇을 계산하는지, 식, 입력별 단위와
필수 여부, 출력, 가정과 한계, 출처, 채워 넣는 템플릿을 정리했습니다.

검증 상태:

- **source_verified**: 인용한 출처와 식을 대조함
- **golden_tested**: 기준 예제로 시험함
- **review_required**: 구현됨, 식 단위 검토 대기
- **estimate_only**: 대략적인 선정용 추정

표의 단위는 엔진의 기본 단위입니다. 같은 물리량이면 어떤 단위로 넣어도 됩니다
(`10 mm`, `0.4 in`). 압력에 (absolute)·(gauge)·(differential) 표시가 있으면 각각
절대압·게이지압·차압으로 넣어야 합니다.

## [볼스크류](ballscrew.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [볼스크류 허용 축하중 운전영역](ballscrew.md#ballscrewallowable-axial-load-envelopev1)<br>`ballscrew.allowable-axial-load-envelope.v1` | `staticAllowableLoad`, `lifeAllowableLoad`, `allowableAxialLoad`, `limitingSource`, `conditionsCheck` | source_verified |
| [볼스크류축 가속 토크·모터 토크 (부하·관성 토크 한 번에)](ballscrew.md#ballscrewaxis-acceleration-torquev1)<br>`ballscrew.axis-acceleration-torque.v1` | `linearSpeed`, `motorAngularSpeed`, `linearAcceleration`, `angularAcceleration`, `frictionForce`, `axialForce`, `loadTorque`, `screwInertia`, `linearMassInertia`, `totalInertia`, `linearInertiaTorque`, `rotaryInertiaTorque`, `inertiaTorque`, `accelerationTorque`, `decelerationTorque` | source_verified |
| [볼스크류 좌굴 허용하중 경간 운전영역](ballscrew.md#ballscrewbuckling-load-envelopev2)<br>`ballscrew.buckling-load-envelope.v2` | `allowableBucklingLoad`, `governingSpan`, `spanResults` | golden_tested |
| [볼스크류 좌굴 허용하중 (완전형 오일러식)](ballscrew.md#ballscrewbuckling-load-fullv1)<br>`ballscrew.buckling-load-full.v1` | `allowableBucklingLoad`, `criticalBucklingLoad`, `secondMoment`, `equivalentSupportCoefficient` | golden_tested |
| [볼스크류 위험속도 경간 운전영역](ballscrew.md#ballscrewcritical-speed-envelopev2)<br>`ballscrew.critical-speed-envelope.v2` | `criticalSpeed`, `governingSpan`, `spanResults`, `candidateSpeedMargin`, `candidateVerdict` | golden_tested |
| [볼스크류 위험속도 (완전형 Rayleigh식)](ballscrew.md#ballscrewcritical-speed-fullv1)<br>`ballscrew.critical-speed-full.v1` | `criticalSpeed`, `undampedCriticalSpeed`, `equivalentSupportCoefficient`, `candidateSpeedMargin`, `candidateVerdict` | golden_tested |
| [볼스크류 DN 한계 회전수](ballscrew.md#ballscrewdn-limitv2)<br>`ballscrew.dn-limit.v2` | `dnLimitedSpeed` | golden_tested |
| [볼스크류 등가 평균 축하중 (deprecated)](ballscrew.md#ballscrewequivalent-mean-loadv1)<br>`ballscrew.equivalent-mean-load.v1` | `equivalentMeanForce` | review_required |
| [모터 토크·볼스크류 제약 기반 최대 적재량](ballscrew.md#ballscrewinverse-payloadv1)<br>`ballscrew.inverse-payload.v1` | `linearSpeed`, `acceleration`, `torqueLimitedMass`, `axialLoadLimitedMass`, `maximumPayloadMass`, `fixedMotorTorque`, `torquePerMass`, `axialForcePerMass`, `limitingSource` | source_verified |
| [하중계수를 반영한 볼스크류 정격 수명](ballscrew.md#ballscrewlifev1)<br>`ballscrew.life.v1` | `lifeRevolutions`, `lifeDistance`, `lifeHours` | review_required |
| [직선 질량의 볼스크류축 환산 관성](ballscrew.md#ballscrewlinear-mass-inertiav1)<br>`ballscrew.linear-mass-inertia.v1` | `inertia` | source_verified |
| [볼스크류 저항 부하 토크](ballscrew.md#ballscrewload-torquev2)<br>`ballscrew.load-torque.v2` | `loadTorque` | golden_tested |
| [볼스크류 재료 허용 축하중](ballscrew.md#ballscrewmaterial-allowable-loadv1)<br>`ballscrew.material-allowable-load.v1` | `allowableMaterialLoad` | source_verified |
| [볼스크류 사이클 평균 회전수](ballscrew.md#ballscrewmean-rotation-speedv1)<br>`ballscrew.mean-rotation-speed.v1` | `meanAngularSpeed`, `meanRevolutionsPerMinute` | golden_tested |
| [볼스크류 축 이론 위치 분해능](ballscrew.md#ballscrewposition-resolutionv1)<br>`ballscrew.position-resolution.v1` | `positionResolution` | review_required |
| [볼스크류 축 종합 위치결정정도](ballscrew.md#ballscrewpositioning-accuracy-sumv1)<br>`ballscrew.positioning-accuracy-sum.v1` | `totalPositioningError`, `rootSumSquareComparison` | golden_tested |
| [볼스크류 예압 기준토크](ballscrew.md#ballscrewpreload-torquev1)<br>`ballscrew.preload-torque.v1` | `preloadTorque`, `leadAngleTangent` | golden_tested |
| [볼스크류 정격수명 시간 (평균 회전수 기준)](ballscrew.md#ballscrewrated-life-hoursv1)<br>`ballscrew.rated-life-hours.v1` | `lifeHours` | golden_tested |
| [볼스크류축 최대 회전수·이송속도](ballscrew.md#ballscrewspeed-envelopev1)<br>`ballscrew.speed-envelope.v1` | `maximumScrewSpeed`, `maximumMotorSpeed`, `maximumLinearSpeed`, `limitingSource`, `limitsNotChecked` | source_verified |
| [볼스크류 주행수명](ballscrew.md#ballscrewtravel-lifev1)<br>`ballscrew.travel-life.v1` | `travelLife` | golden_tested |

## [보](beam.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [굽힘응력: 굽힘 모멘트와 단면계수 (σ = M/Z)](beam.md#beambending-stressv1)<br>`beam.bending-stress.v1` | `bendingStress`, `yieldSafetyFactor` | source_verified |
| [외팔보 자유단 집중하중](beam.md#beamcantilever-end-loadv1)<br>`beam.cantilever-end-load.v1` | `maximumShear`, `maximumBendingMoment`, `maximumDeflection`, `freeEndSlope`, `stiffnessAtLoad`, `maximumBendingStress`, `yieldSafetyFactor` | golden_tested |
| [외팔보 등분포하중](beam.md#beamcantilever-uniform-loadv1)<br>`beam.cantilever-uniform-load.v1` | `totalLoad`, `maximumShear`, `maximumBendingMoment`, `maximumDeflection`, `freeEndSlope`, `maximumBendingStress`, `yieldSafetyFactor` | golden_tested |
| [양단고정보 중앙 집중하중](beam.md#beamfixed-fixed-center-loadv1)<br>`beam.fixed-fixed-center-load.v1` | `maximumShear`, `maximumBendingMoment`, `centerMoment`, `maximumDeflection`, `stiffnessAtLoad`, `maximumBendingStress`, `yieldSafetyFactor` | golden_tested |
| [양단고정보 등분포하중](beam.md#beamfixed-fixed-uniform-loadv1)<br>`beam.fixed-fixed-uniform-load.v1` | `totalLoad`, `maximumShear`, `maximumBendingMoment`, `centerMoment`, `maximumDeflection`, `maximumBendingStress`, `yieldSafetyFactor` | golden_tested |
| [일단고정·타단안내 보 끝단 집중하중](beam.md#beamfixed-guided-end-loadv1)<br>`beam.fixed-guided-end-load.v1` | `maximumShear`, `maximumBendingMoment`, `maximumDeflection`, `stiffnessAtLoad`, `maximumBendingStress`, `yieldSafetyFactor` | golden_tested |
| [단순지지보 중앙 집중하중](beam.md#beamsimply-supported-center-loadv1)<br>`beam.simply-supported-center-load.v1` | `maximumShear`, `maximumBendingMoment`, `maximumDeflection`, `endSlope`, `stiffnessAtLoad`, `maximumBendingStress`, `yieldSafetyFactor` | golden_tested |
| [단순지지보 임의 위치 집중하중](beam.md#beamsimply-supported-offset-loadv1)<br>`beam.simply-supported-offset-load.v1` | `leftReaction`, `rightReaction`, `maximumShear`, `maximumBendingMoment`, `deflectionAtLoad`, `maximumDeflection`, `maximumDeflectionPosition`, `maximumBendingStress`, `yieldSafetyFactor` | golden_tested |
| [단순지지보 등분포하중](beam.md#beamsimply-supported-uniform-loadv1)<br>`beam.simply-supported-uniform-load.v1` | `totalLoad`, `maximumShear`, `maximumBendingMoment`, `maximumDeflection`, `endSlope`, `maximumBendingStress`, `yieldSafetyFactor` | golden_tested |
| [보의 횡전단응력 (τ = VQ/Ib)](beam.md#beamtransverse-shear-stressv1)<br>`beam.transverse-shear-stress.v1` | `maximumShearStress`, `shearStress`, `crossSectionArea`, `averageShearStress`, `webArea`, `shearStressAtLevel`, `shearYieldStrength`, `safetyFactor` | golden_tested |

## [구름 베어링](bearing.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [회전 베어링 기본 정격 수명](bearing.md#bearingbasic-rating-lifev2)<br>`bearing.basic-rating-life.v2` | `lifeRevolutions`, `lifeHours`, `appliedLoad`, `validation` | golden_tested |
| [베어링 등가 동하중](bearing.md#bearingequivalent-dynamic-loadv1)<br>`bearing.equivalent-dynamic-load.v1` | `equivalentLoad`, `relativeAxialLoad`, `eFactor`, `radialFactorX`, `axialFactorY` | source_verified |
| [ISO 281 신뢰도 계수](bearing.md#bearingreliability-factorv1)<br>`bearing.reliability-factor.v1` | `reliabilityFactor`, `reliabilityTable` | golden_tested |
| [요구 수명 기준 필요 동정격 하중](bearing.md#bearingrequired-dynamic-load-ratingv1)<br>`bearing.required-dynamic-load-rating.v1` | `requiredDynamicLoadRating`, `requiredRevolutions`, `candidateLifeRevolutions`, `candidateLifeHours`, `candidateRatingRatio`, `candidateVerdict` | golden_tested |
| [베어링 정적 안전율](bearing.md#bearingstatic-safetyv1)<br>`bearing.static-safety.v1` | `staticSafetyFactor`, `validation` | golden_tested |

## [벨트·풀리](belt.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [표준 벨트 길이에서 축간거리](belt.md#beltcentre-distance-from-lengthv1)<br>`belt.centre-distance-from-length.v1` | `centreDistance`, `centreDistanceApproximate`, `smallWrapAngle` | golden_tested |
| [벨트 전동 기하: 벨트 길이와 감김각](belt.md#beltdrive-geometryv1)<br>`belt.drive-geometry.v1` | `beltPitchLength`, `beltPitchLengthApproximate`, `smallWrapAngle`, `largeWrapAngle`, `freeSpanLength` | source_verified |
| [허용 응력에서 평벨트 단면·폭](belt.md#beltflat-belt-section-from-stressv1)<br>`belt.flat-belt-section-from-stress.v1` | `tensionRatio`, `centrifugalStress`, `designPower`, `requiredSectionArea`, `requiredWidth`, `tightSideTension` | source_verified |
| [평벨트 장력 (오일러-아이텔바인 식, 원심 장력 포함)](belt.md#beltflat-belt-tensionsv1)<br>`belt.flat-belt-tensions.v1` | `effectiveFrictionCoefficient`, `tensionRatio`, `effectiveTension`, `centrifugalTension`, `tightSideTension`, `slackSideTension`, `initialTension`, `shaftLoad` | source_verified |
| [타이밍 벨트축 저항 토크와 운동학](belt.md#beltpulley-drivev2)<br>`belt.pulley-drive.v2` | `pitchRadius`, `pulleyLoadTorque`, `pulleyAngularSpeed`, `linearSpeed`, `linearAcceleration`, `pulleyAngularAcceleration` | golden_tested |
| [속도비에서 풀리 지름 선정](belt.md#beltpulley-size-from-speed-ratiov1)<br>`belt.pulley-size-from-speed-ratio.v1` | `speedRatio`, `driverDiameter`, `requiredDrivenDiameter`, `beltSpeed`, `actualDrivenSpeed`, `drivenSpeedError` | source_verified |
| [타이밍벨트 기하: 피치원 지름·벨트 잇수·물림 잇수](belt.md#belttiming-belt-geometryv1)<br>`belt.timing-belt-geometry.v1` | `smallPitchDiameter`, `beltSpeed`, `largePitchDiameter`, `speedRatio`, `beltTeeth`, `beltPitchLength`, `smallWrapAngle`, `teethInMesh` | source_verified |
| [V벨트 장력 (쐐기 효과)](belt.md#beltv-belt-tensionsv1)<br>`belt.v-belt-tensions.v1` | `effectiveFrictionCoefficient`, `tensionRatio`, `effectiveTension`, `centrifugalTension`, `tightSideTension`, `slackSideTension`, `initialTension`, `shaftLoad` | source_verified |

## [브레이스 보강](brace.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [대각 브레이스 보강 횡강성](brace.md#bracediagonal-lateral-stiffnessv1)<br>`brace.diagonal-lateral-stiffness.v1` | `braceLength`, `braceAngle`, `braceStiffness`, `totalStiffness`, `lateralDeflection`, `braceAxialForce` | golden_tested |

## [브레이크](brake.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [밴드 브레이크 장력·밴드 폭·두께](brake.md#brakeband-brakev1)<br>`brake.band-brake.v1` | `tightSideTension`, `slackSideTension`, `tensionRatio`, `minimumBandWidth`, `minimumBandThickness` | source_verified |
| [밴드 브레이크 레버 조작력과 자립 조건](brake.md#brakeband-lever-forcev1)<br>`brake.band-lever-force.v1` | `tightSideTension`, `slackSideTension`, `tensionRatio`, `leverForce`, `selfLocking`, `armRatio` | golden_tested |
| [블록(슈) 브레이크 레버 조작력·자립 조건](brake.md#brakeshort-shoev1)<br>`brake.short-shoe.v1` | `equivalentFrictionCoefficient`, `frictionForce`, `normalForce`, `leverForce`, `selfLocking`, `peakLiningPressure` | golden_tested |
| [브레이크·클러치 1회 작동 흡수 에너지와 온도 상승](brake.md#brakeslip-energy-temperature-risev1)<br>`brake.slip-energy-temperature-rise.v1` | `dissipatedEnergy`, `temperatureRise`, `slipTime`, `averageSlipPower` | source_verified |

## [롤러 체인](chain.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [체인 링크 수에서 축간거리](chain.md#chaincentre-distance-from-linksv1)<br>`chain.centre-distance-from-links.v1` | `centreDistance`, `centreDistanceInPitches`, `chainLength`, `smallWrapAngle` | golden_tested |
| [롤러 체인 전동 기하: 스프로킷 피치원·링크 수·체인 속도](chain.md#chaindrive-geometryv1)<br>`chain.drive-geometry.v1` | `smallPitchDiameter`, `largePitchDiameter`, `chainLinks`, `chainLinksEven`, `chainLength`, `chainLinksEvenShorter`, `centreDistanceShorter`, `chainLinksEvenLonger`, `centreDistanceLonger`, `speedRatio`, `largeSprocketSpeed`, `chainMeanSpeed`, `pitchLineSpeedMaximum`, `chordalSpeedVariation` | source_verified |
| [체인 작용 하중과 안전율](chain.md#chainworking-load-safetyv1)<br>`chain.working-load-safety.v1` | `chainPull`, `designChainPull`, `safetyFactor` | golden_tested |

## [클러치](clutch.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [원추(콘) 클러치 전달 토크와 축방향 조작력](clutch.md#clutchcone-torque-capacityv1)<br>`clutch.cone-torque-capacity.v1` | `torqueCapacity`, `actuatingForce`, `coneFaceWidth`, `requiredActuatingForce`, `torqueSafetyFactor`, `maximumPressureUsed` | golden_tested |
| [원판(다판) 클러치 전달 토크와 조작력](clutch.md#clutchdisc-torque-capacityv1)<br>`clutch.disc-torque-capacity.v1` | `torqueCapacity`, `actuatingForce`, `frictionRadius`, `torquePerFace`, `requiredActuatingForce`, `frictionFacesNeeded`, `torqueSafetyFactor`, `maximumPressureUsed` | source_verified |

## [기둥·좌굴](column.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [기둥 좌굴 임계하중 (오일러·존슨 자동 선택)](column.md#columncritical-loadv1)<br>`column.critical-load.v1` | `criticalLoad`, `criticalStress`, `slendernessRatio`, `transitionSlenderness`, `governingMethod`, `candidateSafetyFactor`, `candidateVerdict` | golden_tested |
| [오일러 좌굴 임계하중](column.md#columneuler-critical-loadv1)<br>`column.euler-critical-load.v1` | `criticalLoad`, `effectiveLength`, `candidateSafetyFactor`, `candidateVerdict` | golden_tested |

## [컨베이어](conveyor.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [컨베이어 저항력·관성력·구동 토크](conveyor.md#conveyordrive-loadv2)<br>`conveyor.drive-load.v2` | `acceleration`, `resistingForce`, `inertialForce`, `maximumForce`, `loadTorque`, `loadPower` | source_verified |

## [커플링](coupling.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [커플링 비틀림 변형](coupling.md#couplingtorsional-deflectionv1)<br>`coupling.torsional-deflection.v1` | `angularDeflection` | review_required |

## [이송 구동](drive.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [회전수와 직선 이송 속도 (볼스크류·벨트·랙)](drive.md#drivelinear-feed-speedv1)<br>`drive.linear-feed-speed.v1` | `travelPerRevolution`, `travelPerMotorRevolution`, `feedSpeed`, `driveShaftSpeed`, `motorSpeed` | source_verified |

## [전기](electrical.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [3상 모터 부하 전력과 선전류](electrical.md#electricalthree-phase-motor-loadv1)<br>`electrical.three-phase-motor-load.v1` | `inputPower`, `apparentPower`, `lineCurrent` | golden_tested |

## [피로](fatigue.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [보정 피로한도 (Marin 계수)](fatigue.md#fatigueendurance-limitv1)<br>`fatigue.endurance-limit.v1` | `rotatingBeamEnduranceLimit`, `surfaceFactor`, `sizeFactor`, `loadFactor`, `reliabilityFactor`, `enduranceLimit` | source_verified |
| [평균응력 피로 안전율 (Goodman·Soderberg·Gerber·ASME)](fatigue.md#fatiguemean-stress-safetyv1)<br>`fatigue.mean-stress-safety.v1` | `fatigueSafetyFactor`, `firstCycleYieldSafetyFactor`, `appliedCriterion` | source_verified |
| [S–N 선도 파손 사이클 수](fatigue.md#fatiguesn-cycles-to-failurev1)<br>`fatigue.sn-cycles-to-failure.v1` | `cyclesToFailure`, `coefficientA`, `exponentB` | source_verified |
| [상세 등급(FAT)의 S–N 선도로 구하는 피로 수명과 허용 응력범위 (N = N_ref·(Δσ_ref/Δσ)^m)](fatigue.md#fatiguesn-detail-categoryv1)<br>`fatigue.sn-detail-category.v1` | `cyclesToFailure`, `allowableStressRange`, `referenceStressRange`, `kneeStressRange`, `cutoffStressRange`, `segment`, `slopeUsed` | source_verified |
| [S–N 선도 수명별 피로강도](fatigue.md#fatiguesn-strength-at-lifev1)<br>`fatigue.sn-strength-at-life.v1` | `fatigueStrength` | source_verified |
| [피로 응력집중계수 Kf](fatigue.md#fatiguestress-concentrationv1)<br>`fatigue.stress-concentration.v1` | `fatigueFactor` | golden_tested |

## [끼워맞춤·공차](fit.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [억지 끼워맞춤 면압·응력·전달 토크 (라메 두꺼운 원통)](fit.md#fitinterference-pressurev1)<br>`fit.interference-pressure.v1` | `contactPressure`, `hubTangentialStress`, `hubRadialStress`, `hubVonMisesStress`, `shaftTangentialStress`, `shaftVonMisesStress`, `hubBoreExpansion`, `shaftContraction`, `axialForceCapacity`, `torqueCapacity` | source_verified |
| [ISO 286 끼워맞춤: 구멍·축 허용차와 틈새·죔새](fit.md#fitiso286-fit-limitsv1)<br>`fit.iso286-fit-limits.v1` | `holeUpperDeviation`, `holeLowerDeviation`, `shaftUpperDeviation`, `shaftLowerDeviation`, `holeTolerance`, `shaftTolerance`, `maximumClearance`, `minimumClearance`, `maximumInterference`, `minimumInterference`, `fitType` | source_verified |
| [ISO 286 기본 공차 (IT 등급 계산식)](fit.md#fitiso286-standard-tolerancev1)<br>`fit.iso286-standard-tolerance.v1` | `sizeStepFrom`, `sizeStepTo`, `geometricMeanDiameter`, `toleranceFactor`, `gradeMultiplier`, `standardTolerance` | golden_tested |
| [열박음 조립 가열 온도](fit.md#fitshrink-assembly-temperaturev1)<br>`fit.shrink-assembly-temperature.v1` | `joiningClearance`, `shaftContraction`, `requiredBoreGrowth`, `hubTemperatureRise`, `hubTemperature`, `shaftTemperature` | source_verified |
| [치수 공차 누적 (최악 조건·RSS·통계)](fit.md#fittolerance-stack-upv1)<br>`fit.tolerance-stack-up.v1` | `dimensionCount`, `nominalResult`, `meanResult`, `worstCaseTolerance`, `worstCaseMaximum`, `worstCaseMinimum`, `rssTolerance`, `rssMaximum`, `rssMinimum`, `statisticalMean`, `statisticalSigma`, `statisticalMaximum`, `statisticalMinimum`, `worstCaseVerdict`, `rssVerdict` | golden_tested |

## [유체·배관](fluid.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [질량유량에서 실제 체적유량](fluid.md#fluidactual-volume-flow-from-mass-flowv1)<br>`fluid.actual-volume-flow-from-mass-flow.v1` | `actualVolumetricFlow` | golden_tested |
| [배치 가열 열량과 히터 출력 (Q = m·c·ΔT, P = Q/(t·η))](fluid.md#fluidbatch-heatingv1)<br>`fluid.batch-heating.v1` | `mass`, `densityUsed`, `specificHeatUsed`, `temperatureChange`, `heatRequired`, `heatSupplied`, `heaterPower`, `heatingTime` | source_verified |
| [원형관 대류 열전달계수](fluid.md#fluidcircular-pipe-heat-transfer-coefficientv1)<br>`fluid.circular-pipe-heat-transfer-coefficient.v1` | `heatTransferCoefficient` | golden_tested |
| [원형관 Reynolds 수 (동적 점도 입력)](fluid.md#fluidcircular-pipe-reynolds-dynamic-viscosityv1)<br>`fluid.circular-pipe-reynolds-dynamic-viscosity.v1` | `reynoldsNumber`, `flowRegime` | golden_tested |
| [일정 벽온 원형관의 열교환 길이](fluid.md#fluidconstant-wall-temperature-pipe-lengthv1)<br>`fluid.constant-wall-temperature-pipe-length.v1` | `pipeLength` | golden_tested |
| [유로 단면 평균 유속](fluid.md#fluidcross-section-mean-speedv1)<br>`fluid.cross-section-mean-speed.v1` | `meanSpeed`, `flowArea`, `innerDiameter` | golden_tested |
| [직관 Darcy 마찰 압력손실](fluid.md#fluiddarcy-weisbach-pressure-dropv1)<br>`fluid.darcy-weisbach-pressure-drop.v1` | `pressureDrop` | golden_tested |
| [원형관 난류 가열 Dittus–Boelter 누셀트 수](fluid.md#fluiddittus-boelter-heating-nusseltv1)<br>`fluid.dittus-boelter-heating-nusselt.v1` | `nusseltNumber`, `conditionsCheck` | estimate_only |
| [완전 충만 직사각 유로의 수력반경](fluid.md#fluidfull-rectangular-duct-hydraulic-radiusv1)<br>`fluid.full-rectangular-duct-hydraulic-radius.v1` | `hydraulicRadius`, `hydraulicDiameter` | golden_tested |
| [완전 발달 원형관 층류의 일정 벽온 누셀트 수](fluid.md#fluidfully-developed-laminar-constant-wall-nusseltv1)<br>`fluid.fully-developed-laminar-constant-wall-nusselt.v1` | `nusseltNumber`, `conditionsCheck` | golden_tested |
| [대수평균온도차와 열교환기 전열면적 (A = Q/(U·F·LMTD))](fluid.md#fluidheat-exchanger-lmtdv1)<br>`fluid.heat-exchanger-lmtd.v1` | `greaterTerminalDifference`, `lesserTerminalDifference`, `logMeanTemperatureDifference`, `effectivenessParameterP`, `capacityRatioR`, `correctedMeanTemperatureDifference`, `requiredHeatTransferArea`, `heatDutyFromArea` | golden_tested |
| [수력직경과 동점도를 이용한 Reynolds 수](fluid.md#fluidhydraulic-diameter-reynolds-kinematicv1)<br>`fluid.hydraulic-diameter-reynolds-kinematic.v1` | `reynoldsNumber`, `flowRegime` | golden_tested |
| [이상기체의 밀도](fluid.md#fluidideal-gas-density-from-molar-massv1)<br>`fluid.ideal-gas-density-from-molar-mass.v1` | `density` | golden_tested |
| [완전기체 이상 노즐의 초크 질량유량](fluid.md#fluidideal-isentropic-choked-mass-flowv1)<br>`fluid.ideal-isentropic-choked-mass-flow.v1` | `massFlow` | golden_tested |
| [원형관 층류 Darcy 마찰계수](fluid.md#fluidlaminar-circular-pipe-darcy-factorv1)<br>`fluid.laminar-circular-pipe-darcy-factor.v1` | `darcyFrictionFactor` | golden_tested |
| [원형관 층류 열적 입구 길이 근사](fluid.md#fluidlaminar-circular-pipe-thermal-entry-lengthv1)<br>`fluid.laminar-circular-pipe-thermal-entry-length.v1` | `thermalEntryLength` | golden_tested |
| [실제 체적유량에서 질량유량](fluid.md#fluidmass-flow-from-actual-volume-flowv1)<br>`fluid.mass-flow-from-actual-volume-flow.v1` | `massFlow` | golden_tested |
| [유효흡입양정 NPSHa (흡입측 조건으로부터)](fluid.md#fluidnpsh-availablev1)<br>`fluid.npsh-available.v1` | `surfacePressureHead`, `vaporPressureHead`, `suctionLossHead`, `npshAvailable`, `npshMargin`, `npshRatio`, `npshVerdict` | golden_tested |
| [기준 시험점의 오리피스 미국식 Cv 수치](fluid.md#fluidorifice-us-cv-referencev1)<br>`fluid.orifice-us-cv-reference.v1` | `usLiquidCv` | estimate_only |
| [총괄 열전달 (Q = U·A·ΔT)](fluid.md#fluidoverall-heat-transferv1)<br>`fluid.overall-heat-transfer.v1` | `temperatureDifferenceUsed`, `heatFlow` | golden_tested |
| [Prandtl 수](fluid.md#fluidprandtl-numberv1)<br>`fluid.prandtl-number.v1` | `prandtlNumber` | golden_tested |
| [펌프 상사법칙: 회전수·임펠러 지름 변화의 유량·양정·동력](fluid.md#fluidpump-affinityv1)<br>`fluid.pump-affinity.v1` | `speedRatio`, `diameterRatio`, `newFlow`, `newHead`, `newPower`, `newNpshRequired` | golden_tested |
| [펌프 수동력·축동력·모터 입력 (P = ρgQH/η)](fluid.md#fluidpump-powerv1)<br>`fluid.pump-power.v1` | `hydraulicPower`, `shaftPower`, `motorInputPower`, `overallEfficiency` | source_verified |
| [펌프 비속도와 흡입 비속도 (Ns = N·√Q/H^0.75)](fluid.md#fluidpump-specific-speedv1)<br>`fluid.pump-specific-speed.v1` | `specificSpeedUS`, `specificSpeedMetric`, `specificSpeedDimensionless`, `suctionSpecificSpeedUS`, `suctionSpecificSpeedMetric` | golden_tested |
| [순수 물질의 평형 포화 증기 부피분율](fluid.md#fluidpure-substance-saturated-vapor-fractionv1)<br>`fluid.pure-substance-saturated-vapor-fraction.v1` | `saturatedVolumeFraction` | golden_tested |
| [냉각 유체 유량 (공기·액체): 열부하를 빼낼 체적·질량유량](fluid.md#fluidsensible-cooling-airflowv1)<br>`fluid.sensible-cooling-airflow.v1` | `densityUsed`, `specificHeatUsed`, `requiredActualVolumetricFlow`, `requiredMassFlow` | golden_tested |
| [유체가 얻는 현열 전달률 (공기·액체)](fluid.md#fluidsensible-heat-to-fluidv1)<br>`fluid.sensible-heat-to-fluid.v1` | `massFlowUsed`, `specificHeatUsed`, `heatToFluid` | golden_tested |
| [단일 원형 오리피스의 비압축성 유량](fluid.md#fluidsingle-orifice-incompressible-flowv1)<br>`fluid.single-orifice-incompressible-flow.v1` | `actualVolumetricFlow` | estimate_only |
| [원형관 난류 Colebrook Darcy 마찰계수](fluid.md#fluidturbulent-circular-pipe-colebrook-darcy-factorv1)<br>`fluid.turbulent-circular-pipe-colebrook-darcy-factor.v1` | `darcyFrictionFactor` | golden_tested |
| [미국식 Cv 기준 비초크 액체 유량](fluid.md#fluidus-liquid-cv-unchoked-flowv1)<br>`fluid.us-liquid-cv-unchoked-flow.v1` | `actualVolumetricFlow` | estimate_only |
| [평판·복합벽·원통벽 열전도 (Q = ΔT/ΣR)](fluid.md#fluidwall-conductionv1)<br>`fluid.wall-conduction.v1` | `heatFlow`, `heatFlowDirection`, `overallHeatTransferCoefficient`, `outerDiameter`, `insideSurfaceTemperature`, `interface1Temperature`, `interface2Temperature`, `interface3Temperature`, `outsideSurfaceTemperature` | golden_tested |
| [물·공기 물성치: 온도별 밀도·점도·비열 (1 atm)](fluid.md#fluidwater-air-propertiesv1)<br>`fluid.water-air-properties.v1` | `density`, `dynamicViscosity`, `kinematicViscosity`, `specificHeat` | source_verified |
| [0.1 MPa 안정 액체 물의 동적 점도](fluid.md#fluidwater-dynamic-viscosity-0p1mpav1)<br>`fluid.water-dynamic-viscosity-0p1mpa.v1` | `dynamicViscosity` | golden_tested |
| [수격 작용: 압력파 속도와 급폐쇄 서지압 (Δp = ρ·a·V)](fluid.md#fluidwater-hammer-surgev1)<br>`fluid.water-hammer-surge.v1` | `waveSpeed`, `flowVelocity`, `surgePressure`, `reflectionTime`, `wavePeriod`, `closureType`, `maximumPressure` | golden_tested |

## [플라이휠](flywheel.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [회전 원판·링의 응력 (중공 원판, 원주·반경 방향)](flywheel.md#flywheelannular-disc-stressv1)<br>`flywheel.annular-disc-stress.v1` | `maximumTangentialStress`, `maximumShearStress`, `maximumRadialStress`, `radiusOfMaximumRadialStress`, `outerTangentialStress`, `rimSpeed`, `outerRadiusGrowth`, `tangentialStressAtRadius`, `radialStressAtRadius`, `yieldSafetyFactor` | golden_tested |
| [원판 플라이휠 두께·질량·회전 응력](flywheel.md#flywheeldisc-dimensionsv1)<br>`flywheel.disc-dimensions.v1` | `thickness`, `mass`, `rimSpeed`, `maximumTangentialStress`, `outerRadiusToThickness`, `stressSafetyFactor`, `speedAtAllowableStress` | golden_tested |
| [플라이휠 소요 관성모멘트 (속도 변동률)](flywheel.md#flywheelrequired-inertiav1)<br>`flywheel.required-inertia.v1` | `requiredInertia`, `maximumSpeed`, `minimumSpeed`, `kineticEnergyAtMeanSpeed` | source_verified |

## [기어](gear.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [스퍼기어 물림률 (이끝원·기초원·중심거리)](gear.md#gearcontact-ratiov1)<br>`gear.contact-ratio.v1` | `workingPressureAngle`, `pathOfContact`, `basePitch`, `contactRatio`, `interference` | source_verified |
| [헬리컬기어 치수 (치직각 방식)](gear.md#gearhelical-geometryv1)<br>`gear.helical-geometry.v1` | `transverseModule`, `transversePressureAngle`, `pinionPitchDiameter`, `gearPitchDiameter`, `pinionBaseDiameter`, `gearBaseDiameter`, `addendum`, `dedendum`, `pinionTipDiameter`, `gearTipDiameter`, `pinionRootDiameter`, `gearRootDiameter`, `centreDistance`, `normalPitch`, `transversePitch`, `axialPitch`, `pinionVirtualTeeth`, `gearVirtualTeeth`, `gearRatio` | source_verified |
| [기어 이 굽힘 응력 (루이스식·속도계수)](gear.md#gearlewis-bending-stressv1)<br>`gear.lewis-bending-stress.v1` | `lewisFormFactor`, `velocityFactor`, `bendingStress`, `safetyFactor`, `allowableTangentialForce` | golden_tested |
| [유성 기어 감속비 (윌리스 식)](gear.md#gearplanetary-ratiov1)<br>`gear.planetary-ratio.v1` | `basicRatio`, `coaxialCheck`, `spacingCheck`, `outputMember`, `speedRatio`, `outputRotation`, `outputSpeed`, `outputTorque`, `reactionTorque`, `sunSpeed`, `ringSpeed`, `carrierSpeed` | source_verified |
| [스퍼기어 치면 접촉 응력 (헤르츠)](gear.md#gearspur-contact-stressv1)<br>`gear.spur-contact-stress.v1` | `pinionCurvatureRadius`, `gearCurvatureRadius`, `contactStress`, `stressSafetyFactor`, `loadSafetyFactor` | source_verified |
| [스퍼기어 치수: 피치원 지름·이끝원·중심거리 (모듈·잇수)](gear.md#gearspur-geometryv1)<br>`gear.spur-geometry.v1` | `pinionPitchDiameter`, `gearPitchDiameter`, `addendum`, `dedendum`, `wholeDepth`, `clearance`, `pinionTipDiameter`, `gearTipDiameter`, `pinionRootDiameter`, `gearRootDiameter`, `pinionBaseDiameter`, `gearBaseDiameter`, `circularPitch`, `basePitch`, `centreDistance`, `gearRatio`, `contactRatio`, `interference` | source_verified |
| [직선 베벨기어 피치 원추각·원추거리·치면 하중](gear.md#gearstraight-bevel-geometryv1)<br>`gear.straight-bevel-geometry.v1` | `pinionPitchDiameter`, `gearPitchDiameter`, `pinionPitchConeAngle`, `gearPitchConeAngle`, `coneDistance`, `maximumFaceWidth`, `pinionVirtualTeeth`, `gearVirtualTeeth`, `gearRatio`, `pinionMeanDiameter`, `tangentialForce`, `pinionRadialForce`, `pinionAxialForce`, `gearRadialForce`, `gearAxialForce` | source_verified |
| [스퍼·헬리컬기어 치면 하중 (접선·반경·축방향)](gear.md#geartooth-forcesv1)<br>`gear.tooth-forces.v1` | `torque`, `power`, `pitchLineVelocity`, `transversePressureAngle`, `tangentialForce`, `radialForce`, `axialForce`, `normalForce` | source_verified |
| [기어열 감속비·출력 속도·토크 (잇수)](gear.md#geartrain-ratiov1)<br>`gear.train-ratio.v1` | `overallRatio`, `stageCount`, `overallEfficiency`, `outputSpeed`, `outputTorque`, `outputRotation` | source_verified |
| [웜기어 치수·효율·자립 조건](gear.md#gearworm-geometry-efficiencyv1)<br>`gear.worm-geometry-efficiency.v1` | `wheelPitchDiameter`, `centreDistance`, `axialPitch`, `lead`, `wormPitchDiameter`, `leadAngle`, `normalPressureAngle`, `gearRatio`, `efficiency`, `selfLockingFrictionLimit`, `selfLocking`, `slidingVelocity`, `wheelSpeed` | source_verified |

## [감속기](gearbox.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [감속기 속도·토크·관성 변환](gearbox.md#gearboxkinematicsv1)<br>`gearbox.kinematics.v1` | `motorAngularSpeed`, `motorLoadTorque`, `reflectedInertia` | review_required |
| [감속기 출력 회전수·토크 (모터 쪽 값에서)](gearbox.md#gearboxoutput-from-motorv1)<br>`gearbox.output-from-motor.v1` | `outputAngularSpeed`, `outputTorque`, `outputPower` | source_verified |
| [감속기 비틀림 변형](gearbox.md#gearboxtorsional-deflectionv1)<br>`gearbox.torsional-deflection.v1` | `angularDeflection` | review_required |

## [형상](geometry.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [동심 원통 내용적과 재료 체적](geometry.md#geometryconcentric-cylinder-volumesv1)<br>`geometry.concentric-cylinder-volumes.v1` | `innerVolume`, `materialVolume` | golden_tested |
| [동심 반구 내용적과 껍질 체적](geometry.md#geometryconcentric-hemisphere-volumesv1)<br>`geometry.concentric-hemisphere-volumes.v1` | `innerVolume`, `materialVolume` | golden_tested |
| [동심 구 내용적과 껍질 체적](geometry.md#geometryconcentric-sphere-volumesv1)<br>`geometry.concentric-sphere-volumes.v1` | `innerVolume`, `materialVolume` | golden_tested |
| [직원뿔 체적](geometry.md#geometryright-circular-cone-volumev1)<br>`geometry.right-circular-cone-volume.v1` | `volume` | golden_tested |

## [그리퍼](gripper.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [대칭 마찰 파지 요구력](gripper.md#grippersymmetric-friction-grip-forcev1)<br>`gripper.symmetric-friction-grip-force.v1` | `totalNormalGrippingForce`, `normalForcePerJaw` | golden_tested |

## [볼트 체결](joint.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [볼트의 단순 축 인장 허용하중](joint.md#jointbolt-axial-tensile-allowable-loadv1)<br>`joint.bolt-axial-tensile-allowable-load.v1` | `allowableTensileStress`, `allowableTensileLoad` | golden_tested |
| [볼트 그룹의 직접 전단 (볼트당 하중·전단응력·안전율)](joint.md#jointbolt-group-direct-shearv1)<br>`joint.bolt-group-direct-shear.v1` | `loadPerBolt`, `shearAreaPerPlane`, `shearStress`, `shearStrength`, `safetyFactor` | source_verified |
| [편심 하중을 받는 볼트 그룹 (1차·2차 전단, 볼트별 하중)](joint.md#jointbolt-group-eccentric-shearv1)<br>`joint.bolt-group-eccentric-shear.v1` | `boltCount`, `centroidX`, `centroidY`, `momentAboutCentroid`, `sumOfSquaredRadii`, `primaryShearPerBolt`, `maximumSecondaryShear`, `maximumBoltLoad`, `governingBolt`, `boltLoad1`, `boltLoad2`, `boltLoad3`, `boltLoad4`, `boltLoad5`, `boltLoad6`, `boltLoad7`, `boltLoad8`, `boltLoad9`, `boltLoad10`, `boltLoad11`, `boltLoad12`, `shearAreaPerPlane`, `shearStress`, `bearingStress`, `shearYieldStrength`, `safetyFactor` | golden_tested |
| [볼트·피체결물 강성과 결합 상수](joint.md#jointbolt-member-stiffnessv1)<br>`joint.bolt-member-stiffness.v1` | `washerFaceDiameter`, `shankLengthInGrip`, `boltStiffness`, `memberStiffness`, `jointConstant` | source_verified |
| [볼트 공칭 평균 예압의 유효 조임 토크 추정](joint.md#jointfastener-nominal-effective-torquev1)<br>`joint.fastener-nominal-effective-torque.v1` | `nominalEffectiveTorque` | estimate_only |
| [단일 접촉면 미끄럼 방지를 위한 최소 볼트 수](joint.md#jointfriction-slip-minimum-fastenersv1)<br>`joint.friction-slip-minimum-fasteners.v1` | `minimumFasteners` | golden_tested |
| [미터나사의 인장 응력 단면적](joint.md#jointmetric-thread-stress-areav1)<br>`joint.metric-thread-stress-area.v1` | `pitchDiameter`, `minorDiameter`, `stressDiameter`, `tensileStressArea`, `minorDiameterArea`, `tensileStress` | source_verified |
| [예압된 인장 볼트 체결부의 하중과 안전율](joint.md#jointpreloaded-tension-jointv1)<br>`joint.preloaded-tension-joint.v1` | `boltLoad`, `memberClampForce`, `boltStress`, `proofLoad`, `yieldSafetyFactor`, `loadFactor`, `separationFactor`, `recommendedPreloadReused`, `recommendedPreloadPermanent`, `jointState`, `preloadForce` | golden_tested |
| [균등분담 단일 전단면의 최소 볼트 수](joint.md#jointsingle-shear-minimum-fastenersv1)<br>`joint.single-shear-minimum-fasteners.v1` | `minimumFasteners` | golden_tested |
| [마찰계수로 구하는 볼트 조임 토크와 예압 (VDI 2230, M_A = F_M·(0.16P + 0.58d₂μG + D_Km/2·μK))](joint.md#jointtightening-torque-frictionv1)<br>`joint.tightening-torque-friction.v1` | `tighteningTorque`, `preload`, `pitchTorque`, `threadFrictionTorque`, `threadTorque`, `bearingFrictionTorque`, `nutFactor`, `pitch`, `pitchDiameter`, `effectiveBearingDiameter`, `bearingOuterDiameter`, `holeDiameter` | golden_tested |

## [키·핀](key.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [평행 키 전단·면압 응력과 필요 길이](key.md#keyparallel-key-stressv1)<br>`key.parallel-key-stress.v1` | `shaftSurfaceForce`, `keyShearStress`, `bearingHeight`, `keyBearingStress`, `shearSafetyFactor`, `bearingSafetyFactor`, `governingSafetyFactor`, `minimumLengthShear`, `minimumLengthBearing`, `minimumKeyLength` | source_verified |
| [핀의 단일·이중 전단과 면압](key.md#keypin-shear-bearingv1)<br>`key.pin-shear-bearing.v1` | `shearArea`, `pinShearStress`, `bearingStress`, `shearSafetyFactor`, `bearingSafetyFactor`, `governingSafetyFactor` | golden_tested |

## [조명](lighting.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [광속법 조명 기구 수와 소비 전력](lighting.md#lightinglumen-method-countv1)<br>`lighting.lumen-method-count.v1` | `luminaireCount`, `connectedPower`, `maintainedIlluminance` | golden_tested |

## [LM 가이드](linear-guide.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [LM 가이드 등가 하중](linear-guide.md#linear-guideequivalent-loadv1)<br>`linear-guide.equivalent-load.v1` | `equivalentLoad` | review_required |
| [LM 가이드 수정 정격 수명](linear-guide.md#linear-guidemodified-rating-lifev2)<br>`linear-guide.modified-rating-life.v2` | `adjustedDynamicLoadRating`, `lifeDistance`, `lifeHours`, `validation` | golden_tested |
| [LM 가이드 모멘트 등가하중](linear-guide.md#linear-guidemoment-equivalent-loadv1)<br>`linear-guide.moment-equivalent-load.v1` | `equivalentLoad`, `momentLoad`, `rawEquivalentLoad` | golden_tested |
| [LM 가이드 요구 수명 기준 필요 동정격 하중](linear-guide.md#linear-guiderequired-dynamic-load-ratingv1)<br>`linear-guide.required-dynamic-load-rating.v1` | `requiredDynamicLoadRating`, `requiredTravelDistance`, `candidateLifeDistance`, `candidateLifeHours`, `candidateRatingRatio`, `candidateVerdict` | golden_tested |

## [가공](machining.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [절삭속도·주축 회전수·이송속도·가공시간](machining.md#machiningcutting-speedv1)<br>`machining.cutting-speed.v1` | `spindleSpeed`, `cuttingSpeed`, `feedPerRevolution`, `feedRate`, `cuttingTime`, `partsPerToolLife` | golden_tested |
| [드릴 절삭력·토크·이송분력·동력 (킨츨레)](machining.md#machiningdrilling-cutting-forcev1)<br>`machining.drilling-cutting-force.v1` | `enteringAngleUsed`, `chipThickness`, `specificCuttingForce`, `cuttingForce`, `feedForce`, `spindleTorque`, `spindleSpeed`, `feedRate`, `materialRemovalRate`, `cuttingPower`, `motorPower` | review_required |
| [경제적 절삭속도·최대 생산 절삭속도 (테일러)](machining.md#machiningeconomic-cutting-speedv1)<br>`machining.economic-cutting-speed.v1` | `taylorExponent`, `taylorConstant`, `maximumProductionToolLife`, `maximumProductionCuttingSpeed`, `toolCostPerEdgeUsed`, `equivalentToolingTime`, `economicToolLife`, `economicCuttingSpeed` | golden_tested |
| [밀링 절삭력·절삭동력·토크 (평균 칩 두께, 킨츨레)](machining.md#machiningmilling-cutting-forcev1)<br>`machining.milling-cutting-force.v1` | `engagementAngle`, `meanChipThickness`, `specificCuttingForce`, `teethInCut`, `cuttingForce`, `spindleSpeed`, `cuttingSpeed`, `tableFeedRate`, `materialRemovalRate`, `cuttingPower`, `spindleTorque`, `motorPower` | golden_tested |
| [테일러 공구 수명 (V·Tⁿ = C)](machining.md#machiningtaylor-tool-lifev1)<br>`machining.taylor-tool-life.v1` | `taylorExponent`, `taylorConstant`, `toolLife`, `cuttingSpeedForToolLife` | golden_tested |
| [선삭 절삭력·절삭동력·토크 (킨츨레 비절삭저항)](machining.md#machiningturning-cutting-forcev1)<br>`machining.turning-cutting-force.v1` | `chipThickness`, `specificCuttingForce`, `cuttingForce`, `spindleTorque`, `spindleSpeed`, `materialRemovalRate`, `cuttingPower`, `motorPower` | source_verified |
| [선삭 이론 표면거칠기와 목표 거칠기의 이송 (노즈 반경)](machining.md#machiningturning-surface-roughnessv1)<br>`machining.turning-surface-roughness.v1` | `roughingFeedLimit`, `theoreticalRa`, `theoreticalRz`, `feedForTargetRa`, `finishingFeedLimit`, `feedForTargetRz`, `feedCheck` | source_verified |
| [단위동력법 절삭동력·모터동력·최대 절삭조건](machining.md#machiningunit-power-methodv1)<br>`machining.unit-power-method.v1` | `materialRemovalRate`, `cuttingPower`, `spindleTorque`, `motorPower`, `maximumRemovalRate`, `fullPowerCuttingSpeed`, `fullPowerFeedRate`, `fullPowerSpindleSpeed` | golden_tested |

## [일반 역학](mechanics.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [회전 부하 출력과 가속 종료 시 부하 관성 출력](mechanics.md#mechanicsacceleration-end-load-powerv1)<br>`mechanics.acceleration-end-load-power.v1` | `loadPower`, `accelerationEndLoadInertialPower`, `conditionsCheck` | golden_tested |
| [회전 질량의 원심력 (F = M·R·ω²)](mechanics.md#mechanicscentrifugal-forcev1)<br>`mechanics.centrifugal-force.v1` | `centrifugalForce`, `rotationSpeed`, `tangentialSpeed` | golden_tested |
| [세 구간 추력의 실효값](mechanics.md#mechanicscycle-rms-forcev1)<br>`mechanics.cycle-rms-force.v1` | `rmsForce` | golden_tested |
| [GD²와 관성 모멘트 J 환산 (J = GD²/4)](mechanics.md#mechanicsgd2-inertiav1)<br>`mechanics.gd2-inertia.v1` | `momentOfInertia`, `gd2` | source_verified |
| [헤르츠 접촉응력 (구·원통)](mechanics.md#mechanicshertz-contact-stressv1)<br>`mechanics.hertz-contact-stress.v1` | `contactRadius`, `contactHalfWidth`, `maximumContactPressure`, `maximumShearStress1`, `depthOfMaximumShear1`, `maximumShearStress2`, `depthOfMaximumShear2` | source_verified |
| [균일 중공 원통 중심축 질량관성](mechanics.md#mechanicshollow-cylinder-axial-inertiav1)<br>`mechanics.hollow-cylinder-axial-inertia.v1` | `inertia` | golden_tested |
| [선형 스프링 힘](mechanics.md#mechanicshooke-lawv1)<br>`mechanics.hooke-law.v1` | `force` | review_required |
| [수평 리니어모터 안내면 마찰력](mechanics.md#mechanicshorizontal-linear-motor-guide-frictionv1)<br>`mechanics.horizontal-linear-motor-guide-friction.v1` | `normalForce`, `frictionForce` | golden_tested |
| [직선축 저항력·관성력·필요 힘](mechanics.md#mechanicslinear-axis-forcesv2)<br>`mechanics.linear-axis-forces.v2` | `acceleration`, `resistingForce`, `inertialForce`, `requiredForce`, `gravityForce`, `frictionForce`, `normalForce` | golden_tested |
| [직선 운동 에너지](mechanics.md#mechanicslinear-kinetic-energyv1)<br>`mechanics.linear-kinetic-energy.v1` | `energy` | review_required |
| [직선 기계 동력](mechanics.md#mechanicslinear-powerv1)<br>`mechanics.linear-power.v1` | `power` | source_verified |
| [직선 운동의 회전 운동 변환](mechanics.md#mechanicslinear-to-rotaryv1)<br>`mechanics.linear-to-rotary.v1` | `angularSpeed`, `acceleration`, `angularAcceleration` | source_verified |
| [구간 최대 절대 힘](mechanics.md#mechanicsmaximum-absolute-forcev1)<br>`mechanics.maximum-absolute-force.v1` | `maximumForce` | source_verified |
| [반경 위치 질량의 회전 관성](mechanics.md#mechanicspoint-mass-rotational-inertiav1)<br>`mechanics.point-mass-rotational-inertia.v1` | `inertia` | source_verified |
| [반경 구동의 회전 속도와 각가속도](mechanics.md#mechanicsradius-kinematicsv1)<br>`mechanics.radius-kinematics.v1` | `angularSpeed`, `acceleration`, `angularAcceleration` | review_required |
| [균일 직사각 판 중심 수직축 질량관성](mechanics.md#mechanicsrectangular-plate-centroid-inertiav1)<br>`mechanics.rectangular-plate-centroid-inertia.v1` | `inertia` | golden_tested |
| [균일 중실 직육면체의 질량](mechanics.md#mechanicsrectangular-solid-massv1)<br>`mechanics.rectangular-solid-mass.v1` | `mass` | golden_tested |
| [감속기 환산 관성](mechanics.md#mechanicsreflected-inertiav1)<br>`mechanics.reflected-inertia.v1` | `reflectedInertia` | review_required |
| [정지에서 목표 회전속도까지의 관성 가속 토크](mechanics.md#mechanicsrest-to-speed-inertia-torquev1)<br>`mechanics.rest-to-speed-inertia-torque.v1` | `angularAcceleration`, `loadInertialTorque`, `totalInertialTorque`, `conditionsCheck` | golden_tested |
| [회전 운동 에너지](mechanics.md#mechanicsrotational-kinetic-energyv1)<br>`mechanics.rotational-kinetic-energy.v1` | `energy` | review_required |
| [회전 기계 동력](mechanics.md#mechanicsrotational-powerv1)<br>`mechanics.rotational-power.v1` | `power`, `torque`, `angularSpeed` | source_verified |
| [균일 가는 봉 중심 수직축 질량관성](mechanics.md#mechanicsslender-rod-centroid-inertiav1)<br>`mechanics.slender-rod-centroid-inertia.v1` | `inertia` | golden_tested |
| [균일 중실 직원뿔대의 대칭축 질량관성](mechanics.md#mechanicssolid-conical-frustum-axial-inertiav1)<br>`mechanics.solid-conical-frustum-axial-inertia.v1` | `inertia` | golden_tested |
| [균일 중실 직원뿔대의 질량](mechanics.md#mechanicssolid-conical-frustum-massv1)<br>`mechanics.solid-conical-frustum-mass.v1` | `mass` | golden_tested |
| [중실 원통의 질량과 회전 관성](mechanics.md#mechanicssolid-cylinder-inertiav1)<br>`mechanics.solid-cylinder-inertia.v1` | `mass`, `inertia` | source_verified |
| [균일 중실 구의 중심축 질량관성](mechanics.md#mechanicssolid-sphere-inertiav1)<br>`mechanics.solid-sphere-inertia.v1` | `inertia` | golden_tested |
| [단일 평면 불평형과 평형추 (정적 밸런싱)](mechanics.md#mechanicsstatic-unbalancev1)<br>`mechanics.static-unbalance.v1` | `correctionAngle`, `unbalanceAngle`, `correctionMass`, `correctionRadius`, `unbalanceForce`, `centreOfMassOffset` | golden_tested |
| [회전 관성 합산](mechanics.md#mechanicssum-inertiasv1)<br>`mechanics.sum-inertias.v1` | `totalInertia` | source_verified |

## [운동 프로파일](motion.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [정지-정지 회전 사다리꼴·삼각형 프로파일](motion.md#motionangular-trapezoidal-profilev1)<br>`motion.angular-trapezoidal-profile.v1` | `profileType`, `peakAngularSpeed`, `accelerationTime`, `constantTime`, `decelerationTime`, `totalTime` | source_verified |
| [명령 펄스 주파수](motion.md#motioncommand-pulse-frequencyv1)<br>`motion.command-pulse-frequency.v1` | `frequency` | golden_tested |
| [등각가속 구간 평균 각속도와 각가속도](motion.md#motionconstant-angular-acceleration-segmentv1)<br>`motion.constant-angular-acceleration-segment.v1` | `averageAngularSpeed`, `angularAcceleration` | golden_tested |
| [등가속 직선 구간 평균 속도와 가속도](motion.md#motionconstant-linear-acceleration-segmentv1)<br>`motion.constant-linear-acceleration-segment.v1` | `averageSpeed`, `acceleration` | golden_tested |
| [평균 속도·시간·거리 일관성 검증](motion.md#motionlinear-average-speed-consistencyv2)<br>`motion.linear-average-speed-consistency.v2` | `impliedDistance`, `requiredAverageSpeed`, `validation` | golden_tested |
| [직선축 이동 시간에서 최고 속도·가속도 (또는 최소 이동 시간)](motion.md#motionlinear-move-time-profilev1)<br>`motion.linear-move-time-profile.v1` | `profileType`, `peakSpeed`, `acceleration`, `deceleration`, `accelerationTime`, `constantTime`, `decelerationTime`, `moveTime`, `positioningTime` | source_verified |
| [회전 구간 시간에서 최대 회전속도](motion.md#motionpeak-speed-from-angular-timingv1)<br>`motion.peak-speed-from-angular-timing.v1` | `peakAngularSpeed`, `constantTime` | golden_tested |
| [직선 이동의 부호 있는 수직 변위](motion.md#motionsigned-vertical-displacementv1)<br>`motion.signed-vertical-displacement.v1` | `verticalDisplacement` | source_verified |
| [정지-정지 사다리꼴·삼각형 운동 프로파일](motion.md#motiontrapezoidal-profilev1)<br>`motion.trapezoidal-profile.v1` | `profileType`, `peakSpeed`, `accelerationTime`, `constantTime`, `decelerationTime`, `totalTime`, `accelerationDistance`, `constantDistance`, `decelerationDistance` | golden_tested |

## [광학](optics.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [얇은 렌즈 초점거리](optics.md#opticsthin-lens-focal-lengthv1)<br>`optics.thin-lens-focal-length.v1` | `focalLength` | golden_tested |

## [미끄럼 베어링](plain-bearing.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [저널 베어링 Petroff 마찰 토크와 좀머펠트 수](plain-bearing.md#plain-bearingpetroff-frictionv1)<br>`plain-bearing.petroff-friction.v1` | `frictionTorque`, `powerLoss`, `frictionCoefficient`, `unitLoad`, `sommerfeldNumber`, `clearanceRatio` | golden_tested |
| [미끄럼 베어링(부시) 면압·미끄럼 속도·PV값 검토](plain-bearing.md#plain-bearingpv-checkv1)<br>`plain-bearing.pv-check.v1` | `contactPressure`, `slidingSpeed`, `pvValueMPaMetrePerSecond`, `pressureUtilisation`, `speedUtilisation`, `pvUtilisation` | source_verified |

## [공압](pneumatic.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [복동 실린더 표준 공기 소비량](pneumatic.md#pneumaticair-consumptionv2)<br>`pneumatic.air-consumption.v2` | `extendAreaUsed`, `retractAreaUsed`, `extendStandardVolume`, `retractStandardVolume`, `standardVolumePerCycle`, `standardFlow` | source_verified |
| [공압 실린더 내경 선정 (A = F/(p·η))](pneumatic.md#pneumaticbore-from-forcev1)<br>`pneumatic.bore-from-force.v1` | `requiredForce`, `loadFactorUsed`, `requiredArea`, `minimumBoreDiameter`, `standardBoreDiameter`, `rodDiameterUsed`, `theoreticalForceAtStandardBore`, `loadRatioAtStandardBore`, `candidateTheoreticalForce`, `candidateLoadRatio`, `candidateVerdict` | golden_tested |
| [단로드 공압 실린더 유효 면적](pneumatic.md#pneumaticcylinder-areasv2)<br>`pneumatic.cylinder-areas.v2` | `extendArea`, `retractArea`, `rodArea` | golden_tested |
| [일정 챔버 상태를 가정한 실린더 이상 속도](pneumatic.md#pneumaticflow-speed-upper-boundv2)<br>`pneumatic.flow-speed-upper-bound.v2` | `effectiveAreaUsed`, `idealSpeedUpperBound`, `idealMoveTimeLowerBound`, `workingVolumetricFlow` | estimate_only |
| [완전기체 음속 임계 압력비](pneumatic.md#pneumaticisentropic-critical-pressure-ratiov1)<br>`pneumatic.isentropic-critical-pressure-ratio.v1` | `criticalPressureRatio` | golden_tested |
| [ISO 6358 소닉 컨덕턴스 표준 유량](pneumatic.md#pneumaticiso6358-flowv2)<br>`pneumatic.iso6358-flow.v2` | `standardFlow`, `pressureRatio`, `flowFactor` | golden_tested |
| [실린더 이동부 운동 에너지](pneumatic.md#pneumatickinetic-energyv1)<br>`pneumatic.kinetic-energy.v1` | `kineticEnergy` | review_required |
| [공압 실린더 순추력](pneumatic.md#pneumaticnet-forcev2)<br>`pneumatic.net-force.v2` | `driveAreaUsed`, `backAreaUsed`, `drivePressureForce`, `backPressureForce`, `netForce` | source_verified |
| [압축공기 리시버 탱크 용량, 충전 시간, 공급 시간](pneumatic.md#pneumaticreceiver-sizingv1)<br>`pneumatic.receiver-sizing.v1` | `minimumReceiverVolume`, `pumpUpTime`, `supplyTime`, `requiredReceiverVolume` | golden_tested |
| [목표 이동시간 기반 평균 표준 유량](pneumatic.md#pneumaticrequired-average-flowv2)<br>`pneumatic.required-average-flow.v2` | `requiredStandardFlow` | source_verified |
| [공압 실린더 이론 추력](pneumatic.md#pneumatictheoretical-forcev1)<br>`pneumatic.theoretical-force.v1` | `effectiveAreaUsed`, `theoreticalForce`, `extendForce`, `retractForce` | golden_tested |

## [압력용기](pressure.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [게이지압과 주변압에서 절대압](pressure.md#pressureabsolute-from-gaugev1)<br>`pressure.absolute-from-gauge.v1` | `absolutePressure` | golden_tested |
| [ASME 2025 원통 쉘 원주응력 압력항](pressure.md#pressureasme-2025-cylindrical-hoop-termv1)<br>`pressure.asme-2025-cylindrical-hoop-term.v1` | `pressureTerm`, `conditionsCheck` | golden_tested |
| [ASME 2025 원통 쉘 길이응력 압력항](pressure.md#pressureasme-2025-cylindrical-longitudinal-termv1)<br>`pressure.asme-2025-cylindrical-longitudinal-term.v1` | `pressureTerm`, `conditionsCheck` | golden_tested |
| [ASME 2025 반구형 헤드 내부압력 유효 두께항](pressure.md#pressureasme-2025-hemispherical-thickness-termv1)<br>`pressure.asme-2025-hemispherical-thickness-term.v1` | `effectiveThicknessTerm`, `conditionsCheck` | golden_tested |
| [ASME 2025 구형 쉘·반구형 헤드 압력항](pressure.md#pressureasme-2025-spherical-or-hemispherical-termv1)<br>`pressure.asme-2025-spherical-or-hemispherical-term.v1` | `pressureTerm`, `conditionsCheck` | golden_tested |
| [원뿔 및 너클 두 부위의 제한 압력 선택](pressure.md#pressureconical-knuckle-limiting-pressurev1)<br>`pressure.conical-knuckle-limiting-pressure.v1` | `twoPartLimitingPressure` | golden_tested |
| [두꺼운 벽 원통의 응력 (라메 공식, 내압·외압)](pressure.md#pressurethick-wall-cylinder-stressv1)<br>`pressure.thick-wall-cylinder-stress.v1` | `boreTangentialStress`, `boreRadialStress`, `outerTangentialStress`, `outerRadialStress`, `axialStress`, `boreMaximumShearStress`, `boreVonMisesStress`, `outerVonMisesStress`, `wallThicknessToInnerRadius`, `tangentialStressAtRadius`, `radialStressAtRadius`, `yieldSafetyFactor` | golden_tested |
| [두꺼운 벽 원통의 필요 두께 (라메·클라바리노·버니)](pressure.md#pressurethick-wall-cylinder-thicknessv1)<br>`pressure.thick-wall-cylinder-thickness.v1` | `wallThickness`, `outerDiameter`, `radiusRatio`, `thinWallThickness`, `thicknessToDiameter` | golden_tested |
| [얇은 벽 압력용기 응력: 원통 원주·축방향, 구 (pD/2t)](pressure.md#pressurethin-wall-stressv1)<br>`pressure.thin-wall-stress.v1` | `hoopStress`, `axialStress`, `sphereStress`, `radiusToThickness`, `meanDiameterUsed`, `yieldSafetyFactor` | source_verified |

## [랙·피니언](rack-pinion.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [랙·피니언축 저항 토크와 운동학](rack-pinion.md#rack-piniondrivev2)<br>`rack-pinion.drive.v2` | `pitchDiameter`, `pitchRadius`, `pinionLoadTorque`, `pinionAngularSpeed`, `linearSpeed`, `linearAcceleration`, `pinionAngularAcceleration` | golden_tested |

## [회전축](rotary.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [회전축 저항 부하 토크](rotary.md#rotaryresisting-torquev2)<br>`rotary.resisting-torque.v2` | `loadTorque` | source_verified |

## [이송 나사](screw.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [운동용 나사 몸체·나사산 응력](screw.md#screwpower-screw-thread-stressesv1)<br>`screw.power-screw-thread-stresses.v1` | `rootDiameter`, `meanDiameter`, `bodyShearStress`, `bodyAxialStress`, `threadBearingStress`, `threadRootBendingStress`, `vonMisesStress`, `maximumShearStress` | source_verified |
| [운동용 나사 올림·내림 토크와 효율](screw.md#screwpower-screw-torquev1)<br>`screw.power-screw-torque.v1` | `meanDiameter`, `rootDiameter`, `lead`, `leadAngle`, `threadRaisingTorque`, `collarTorque`, `raisingTorque`, `threadLoweringTorque`, `loweringTorque`, `efficiency`, `threadEfficiency`, `selfLocking` | source_verified |

## [단면 성질](section.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [원형 중공(파이프) 단면 성질](section.md#sectionhollow-roundv1)<br>`section.hollow-round.v1` | `area`, `secondMoment`, `sectionModulus`, `polarMoment`, `polarSectionModulus`, `radiusOfGyration` | golden_tested |
| [직사각형 단면 성질](section.md#sectionrectanglev1)<br>`section.rectangle.v1` | `area`, `secondMoment`, `sectionModulus`, `secondMomentWeak`, `sectionModulusWeak`, `minimumRadiusOfGyration` | golden_tested |
| [각관(사각 중공) 단면 성질](section.md#sectionrectangular-tubev1)<br>`section.rectangular-tube.v1` | `area`, `secondMoment`, `sectionModulus`, `secondMomentWeak`, `sectionModulusWeak`, `minimumRadiusOfGyration` | golden_tested |
| [원형 단면 성질](section.md#sectionsolid-roundv1)<br>`section.solid-round.v1` | `area`, `secondMoment`, `sectionModulus`, `polarMoment`, `polarSectionModulus`, `radiusOfGyration` | golden_tested |

## [서보 모터·드라이버](servo.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [수직축 브레이크·정지 유지 토크](servo.md#servobrake-holding-torquev1)<br>`servo.brake-holding-torque.v1` | `requiredBrakeTorque`, `netHoldingForce`, `holdingMass`, `candidateTorqueRatio`, `candidateVerdict` | review_required |
| [원심 팬·펌프의 동적 상사 부하 토크](servo.md#servocentrifugal-load-torque-affinityv1)<br>`servo.centrifugal-load-torque-affinity.v1` | `torqueMagnitude` | estimate_only |
| [토크 상수 기반 모터 전류](servo.md#servocurrent-from-torquev1)<br>`servo.current-from-torque.v1` | `current` | review_required |
| [왕복 사이클 실효(RMS) 토크](servo.md#servocycle-rms-torquev1)<br>`servo.cycle-rms-torque.v1` | `cycleRmsTorque`, `cyclePeakTorque`, `cycleTime`, `motionTime`, `dutyRatio`, `segmentCount`, `segmentTable` | golden_tested |
| [모터 권선 등가 전압](servo.md#servoelectrical-voltagev1)<br>`servo.electrical-voltage.v1` | `requiredVoltage` | review_required |
| [제공 곡선 부재 시 서보 토크 상한 근사](servo.md#servoestimated-torque-envelopev2)<br>`servo.estimated-torque-envelope.v2` | `continuousAvailableTorque`, `peakAvailableTorque`, `speedFactor`, `region` | estimate_only |
| [부하·로터 관성비 (감속비 반영)](servo.md#servoinertia-ratiov1)<br>`servo.inertia-ratio.v1` | `reflectedLoadInertia`, `inertiaRatio` | source_verified |
| [감속·수직 이동 회생 가능 에너지](servo.md#servoregeneration-energyv2)<br>`servo.regeneration-energy.v2` | `rotationalEnergyReleased`, `gravitationalEnergyReleased`, `mechanicalEnergyReleased`, `regenerativeEnergy` | source_verified |
| [서보 구간별 피크·실효 토크](servo.md#servotorque-profilev2)<br>`servo.torque-profile.v2` | `accelerationInertialTorque`, `decelerationInertialTorque`, `accelerationTorque`, `constantTorque`, `decelerationTorque`, `holdingTorque`, `peakTorque`, `rmsTorque` | golden_tested |

## [축 설계](shaft.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [축 비틀림각과 비틀림 강성](shaft.md#shaftangle-of-twistv1)<br>`shaft.angle-of-twist.v1` | `twistAngle`, `torsionalStiffness` | golden_tested |
| [축 조합응력 (굽힘·비틀림·축력, von Mises)](shaft.md#shaftcombined-stressv1)<br>`shaft.combined-stress.v1` | `bendingStress`, `axialStress`, `shearStress`, `vonMisesStress`, `maximumShearStress`, `yieldSafetyFactor` | golden_tested |
| [피로하중 축 최소 지름 (DE-Goodman)](shaft.md#shaftfatigue-minimum-diameterv1)<br>`shaft.fatigue-minimum-diameter.v1` | `minimumDiameter`, `candidateSafetyFactor`, `candidateDiameterRatio`, `candidateVerdict` | source_verified |
| [집중질량을 단 축의 1차 위험속도 (레일리·던커리)](shaft.md#shaftlumped-mass-critical-speedv1)<br>`shaft.lumped-mass-critical-speed.v1` | `rayleighCriticalSpeed`, `dunkerleyCriticalSpeed`, `shaftCriticalSpeed`, `dunkerleyWithShaftCriticalSpeed`, `deflectionAtMass1`, `deflectionAtMass2`, `deflectionAtMass3`, `deflectionAtMass4`, `deflectionAtMass5`, `deflectionAtMass6`, `criticalToOperatingRatio`, `speedVerdict` | golden_tested |
| [정하중 축 최소 지름](shaft.md#shaftstatic-minimum-diameterv1)<br>`shaft.static-minimum-diameter.v1` | `minimumDiameter`, `minimumDiameterMaxShear`, `candidateSafetyFactor`, `candidateDiameterRatio`, `candidateVerdict` | golden_tested |
| [축 비틀림 전단응력](shaft.md#shafttorsional-stressv1)<br>`shaft.torsional-stress.v1` | `maximumShearStress`, `polarMoment` | golden_tested |

## [완충기](shock.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [쇼크 업소버 흡수 에너지](shock.md#shockabsorption-energyv1)<br>`shock.absorption-energy.v1` | `absorbedEnergy`, `equivalentMass` | review_required |

## [스프링](spring.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [압축 코일 스프링 좌굴 (임계 처짐·안정 자유 길이)](spring.md#springcompression-bucklingv1)<br>`spring.compression-buckling.v1` | `endConditionConstant`, `effectiveSlenderness`, `stableFreeLengthLimit`, `criticalDeflection`, `deflectionMargin`, `absolutelyStable` | golden_tested |
| [압축 코일 스프링 피로 안전율 (Zimmerli)](spring.md#springcompression-fatiguev1)<br>`spring.compression-fatigue.v1` | `bergstrasserFactor`, `alternatingStress`, `meanStress`, `torsionalUltimateStrength`, `enduranceIntercept`, `alternatingStrength`, `fatigueSafetyFactor`, `maximumStress`, `maximumForcePerSpring`, `minimumForcePerSpring` | source_verified |
| [원통 코일 압축 스프링 상수](spring.md#springcompression-ratev1)<br>`spring.compression-rate.v1` | `springRate`, `combinedSpringRate` | review_required |
| [압축 코일 스프링 정하중 설계 (응력·밀착 길이·안전율)](spring.md#springcompression-static-designv1)<br>`spring.compression-static-design.v1` | `springIndex`, `bergstrasserFactor`, `wahlFactor`, `activeCoils`, `springRate`, `solidLength`, `yieldForce`, `solidSafeFreeLength`, `freeLengthUsed`, `pitch`, `forceAtSolid`, `stressAtSolid`, `safetyFactorAtSolid`, `workingForceUsed`, `workingStress`, `workingDeflection`, `workingSafetyFactor`, `fractionalOverrun`, `totalForce`, `combinedSpringRate` | source_verified |
| [접시 스프링 하중·응력·적층·피로 수명](spring.md#springdisc-springv1)<br>`spring.disc-spring.v1` | `diameterRatio`, `coneAngle`, `effectiveOuterDiameter`, `k1`, `k2`, `k3`, `k4`, `flatForce`, `flatCompressiveStress`, `freeStackLength`, `proportionCheck`, `deflectionPerDisc`, `force`, `stackForce`, `stackDeflection`, `loadedStackLength`, `springRate`, `stackSpringRate`, `stressPoint0`, `stressPoint1`, `stressPoint2`, `stressPoint3`, `minimumForce`, `stressPoint2Minimum`, `stressPoint3Minimum`, `criticalPoint`, `fatigueGroup`, `fatigueLife`, `fatigueLifeRange` | golden_tested |
| [인장 코일 스프링 설계 (초기 장력·훅 응력)](spring.md#springextension-designv1)<br>`spring.extension-design.v1` | `springIndex`, `bergstrasserFactor`, `activeCoils`, `springRate`, `freeLength`, `deflection`, `loadedLength`, `initialStress`, `preferredInitialStressMinimum`, `preferredInitialStressMaximum`, `bodyStress`, `bodySafetyFactor`, `hookBendingStress`, `hookBendingSafetyFactor`, `hookTorsionStress`, `hookTorsionSafetyFactor`, `maximumForcePerSpring`, `combinedSpringRate` | source_verified |
| [코일 스프링 서징 고유진동수](spring.md#springsurge-frequencyv1)<br>`spring.surge-frequency.v1` | `springRate`, `activeCoilMass`, `surgeFrequency`, `frequencyRatio`, `maximumExcitationFrequency` | source_verified |
| [비틀림 코일 스프링 설계 (굽힘 응력·각 강성)](spring.md#springtorsion-designv1)<br>`spring.torsion-design.v1` | `springIndex`, `stressCorrectionFactor`, `bendingStress`, `yieldMoment`, `safetyFactor`, `activeTurns`, `torsionalStiffness`, `torquePerTurn`, `angularDeflection`, `bodyAngularDeflection`, `loadedMeanDiameter`, `loadedInsideDiameter`, `pinClearance` | source_verified |
| [스프링 강선 인장강도와 허용응력](spring.md#springwire-strengthv1)<br>`spring.wire-strength.v1` | `tensileStrength`, `compressionAllowableShear`, `torsionalUltimateStrength`, `extensionBodyAllowableShear`, `extensionHookAllowableShear`, `extensionHookAllowableBending`, `torsionSpringBendingYield`, `exponent`, `materialClass` | source_verified |

## [구조·진동](structure.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [자세 변화(피칭·요잉)에 의한 위치 오차](structure.md#structureangular-offset-errorv1)<br>`structure.angular-offset-error.v1` | `positioningError` | golden_tested |
| [단축 평균 법선응력으로부터 축력](structure.md#structureaxial-force-from-average-stressv1)<br>`structure.axial-force-from-average-stress.v1` | `axialForce` | golden_tested |
| [대표 보 하중 조건의 최대 굽힘 모멘트](structure.md#structurebeam-max-momentv1)<br>`structure.beam-max-moment.v1` | `maximumBendingMoment` | review_required |
| [하중과 처짐의 등가 강성](structure.md#structureequivalent-stiffnessv1)<br>`structure.equivalent-stiffness.v1` | `stiffness` | review_required |
| [완전 구속 막대의 열응력 크기](structure.md#structurefully-restrained-thermal-stressv1)<br>`structure.fully-restrained-thermal-stress.v1` | `thermalStressMagnitude` | golden_tested |
| [평면응력 주응력·최대 전단응력 (모어 원)](structure.md#structureprincipal-stressesv1)<br>`structure.principal-stresses.v1` | `principalStressA`, `principalStressB`, `principalStress1`, `principalStress2`, `principalStress3`, `maximumInPlaneShearStress`, `absoluteMaximumShearStress`, `averageNormalStress`, `principalAngle`, `maximumShearAngle`, `vonMisesStress`, `rotatedNormalStressX`, `rotatedNormalStressY`, `rotatedShearStress` | golden_tested |
| [1자유도 고유진동수](structure.md#structuresingle-dof-frequencyv1)<br>`structure.single-dof-frequency.v1` | `naturalFrequency` | review_required |
| [정적 파손 안전율 (최대전단·폰미세스·쿨롱-모어·수정 모어)](structure.md#structurestatic-failure-safetyv1)<br>`structure.static-failure-safety.v1` | `principalStress1`, `principalStress2`, `principalStress3`, `vonMisesStress`, `maximumShearStress`, `distortionEnergySafetyFactor`, `maximumShearSafetyFactor`, `shearYieldStrength`, `coulombMohrSafetyFactor`, `coulombMohrShearYieldStrength`, `brittleCoulombMohrSafetyFactor`, `modifiedMohrSafetyFactor` | golden_tested |
| [발열에 의한 열변위](structure.md#structurethermal-displacementv1)<br>`structure.thermal-displacement.v1` | `thermalDisplacement` | golden_tested |

## [진공](vacuum.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [진공 흡착 필요 유효 면적](vacuum.md#vacuumrequired-areav1)<br>`vacuum.required-area.v1` | `requiredTotalArea`, `requiredAreaPerCup`, `idealCupDiameter`, `candidateTotalArea`, `candidateHoldingForce`, `candidateForceRatio`, `candidateVerdict` | review_required |
| [진공 흡착 필요 유지력](vacuum.md#vacuumrequired-holding-forcev1)<br>`vacuum.required-holding-force.v1` | `requiredHoldingForce`, `conditionsCheck` | source_verified |
| [진공 패드 이론 흡착력 (F = Δp·A)](vacuum.md#vacuumsuction-cup-holding-forcev1)<br>`vacuum.suction-cup-holding-force.v1` | `effectiveArea`, `theoreticalHoldingForce`, `allowableHoldingForce`, `liftableMass` | source_verified |

## [진동](vibration.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [보의 굽힘 고유진동수 (지지 조건별, 1~3차 모드)](vibration.md#vibrationbeam-natural-frequencyv1)<br>`vibration.beam-natural-frequency.v1` | `naturalFrequencyMode1`, `naturalFrequencyMode2`, `naturalFrequencyMode3`, `excitationToFirstModeRatio`, `resonanceCheck` | golden_tested |
| [방진: 스프링 위 고유진동수, 진동 전달률과 필요 스프링 강성](vibration.md#vibrationisolation-transmissibilityv1)<br>`vibration.isolation-transmissibility.v1` | `naturalFrequency`, `staticDeflection`, `frequencyRatio`, `transmissibility`, `isolationEfficiency`, `isolationRegion`, `transmittedForce`, `requiredNaturalFrequency`, `requiredStaticDeflection`, `requiredSpringRate`, `requiredSpringRatePerMount` | source_verified |
| [가감속 후 잔류 진동 진폭](vibration.md#vibrationresidual-after-pulsev1)<br>`vibration.residual-after-pulse.v1` | `residualAmplitude`, `staticDeflection`, `periodsInPulse`, `nextQuietDuration` | golden_tested |
| [진동 감쇠 안정 시간](vibration.md#vibrationsettling-timev1)<br>`vibration.settling-time.v1` | `settlingTime`, `dampedFrequency` | golden_tested |
| [급가속 시 프레임 최대 변위 (계단 하중 응답)](vibration.md#vibrationstep-force-responsev1)<br>`vibration.step-force-response.v1` | `staticDeflection`, `peakDeflection`, `dynamicAmplification` | golden_tested |

## [용접](weld.md)

| 공식 | 계산 결과 | 검증 |
|---|---|---|
| [필릿 용접의 목두께 전단응력](weld.md#weldfillet-direct-shearv1)<br>`weld.fillet-direct-shear.v1` | `throatThickness`, `throatArea`, `throatShearStress`, `safetyFactor`, `minimumWeldLength` | source_verified |
| [편심 하중을 받는 필릿 용접군의 최대 전단응력](weld.md#weldfillet-group-torsionv1)<br>`weld.fillet-group-torsion.v1` | `throatArea`, `centroidOffset`, `polarMoment`, `torsionalMoment`, `primaryShearStress`, `maximumSecondaryShearStress`, `maximumShearStress` | source_verified |
