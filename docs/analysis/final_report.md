# EMV Bus Distance Calculator 프로젝트 분석 최종 보고서

분석 대상: `https://github.com/silverchan1027/EMV-Bus-Distance-Calculator`

작성일: 2026-07-28

## 1. 분석 범위

본 보고서는 사용자가 지정한 학습 단계에 따라 코드를 수정하지 않고 저장소 전체를 분석한 결과다. 분석은 프로젝트 구조, 실행 흐름, 거리 계산 알고리즘, 도메인 모델, SRS와 구현 비교, 실험 결과, 현재 프로젝트 상태 평가 순서로 진행했다.

## 2. 핵심 결론

이 프로젝트는 KTDB Node-Link와 BMS 정류장 데이터를 이용해 버스 정류장 간 도로망 거리 계산을 실험하는 프로토타입이다. 구현은 대표 노드 방식과 Projection Point 방식을 비교하며, Projection Point 방식이 대표 노드 방식의 과대 산정 문제를 일부 줄이는 방향을 보인다.

다만 정식 SRS가 없고, 실험 파라미터가 코드에 고정되어 있으며, 현재 결과는 2개 구간뿐이다. 따라서 현재 상태는 운영 가능한 범용 거리 엔진이라기보다 "핵심 아이디어 검증용 연구 프로토타입"으로 평가하는 것이 정확하다.

## 3. 프로젝트 구조

`src`는 데이터 로딩, 매칭, 그래프 생성, 최단경로, 비교, 경로 export, 지도 시각화로 나뉜다. `data/raw`에는 BMS CSV가 있고, `data/ktdb`에는 KTDB Node/Link Shapefile이 있다. `output`에는 비교 CSV와 HTML 지도 결과가 있다.

## 4. 실행 흐름

실행 진입점은 `src/main.py`다. BMS/KTDB 데이터를 로딩한 뒤 고정 노선 `208000016`의 정류장 순서 68-70을 선택한다. 이후 정류장 좌표를 KTDB CRS로 변환하고 최근접 Link를 찾은 뒤, Projection Point와 대표 Node를 계산한다. KTDB Link 기반 그래프를 만들고, 대표 노드 방식과 Projection Point 방식의 Dijkstra 거리를 계산한 뒤 BMS 거리와 비교한다.

## 5. 거리 계산 알고리즘

대표 노드 방식은 정류장마다 최근접 Link의 F_NODE/T_NODE 중 가까운 노드를 대표 Node로 선택하고 대표 Node 간 Dijkstra 거리를 계산한다.

Projection Point 방식은 정류장을 Link geometry 위에 투영하고, 출발/도착 Link의 F_NODE/T_NODE 4개 조합을 모두 계산한다. 총거리는 `출발부분거리 + Node 간 Dijkstra 거리 + 도착부분거리`이며, 유효 후보 중 최소값을 선택한다. 동일 Link에 있는 두 정류장은 투영점 간 내부 거리 차이를 사용한다.

현재 구현은 KDTree를 사용하지 않는다. `cKDTree` import는 있지만 최근접 탐색은 GeoPandas `sjoin_nearest()`로 수행된다.

## 6. 도메인 모델

핵심 도메인은 Bus Stop, Route Stop Sequence, KTDB Node, KTDB Link, Representative Node, Projection Point, Access Distance, Network Distance, Egress Distance, BMS Distance, Distance Reference로 정리된다. 현재는 명시적 도메인 클래스 없이 DataFrame 컬럼 중심으로 표현된다.

## 7. SRS와 구현 비교

정식 SRS 문서는 저장소에서 확인되지 않았다. README의 목표와 비교하면 KTDB Node-Link 활용, Dijkstra 기반 거리 계산, 기존 GIS 거리 비교는 구현되어 있다. 그러나 범용 실행, 거리 정의 문서화, 방향성 정책, BMS 거리 우선순위, batch 실험 설계는 아직 부족하다.

## 8. 실험 결과

현재 실험 결과는 2개 구간이다.

| 구간 | BMS 확정거리(m) | 대표 노드 KTDB(m) | Projection KTDB(m) | Projection 개선량(m) |
| --- | ---: | ---: | ---: | ---: |
| 성락교회 -> 도림마을금고 | 460.0 | 756.09 | 635.63 | 120.46 |
| 도림마을금고 -> 문래우체국.문래예술공단 | 810.0 | 1358.61 | 1350.86 | 7.75 |

Projection Point 방식은 첫 번째 구간에서 눈에 띄게 개선되었으나, 두 번째 구간에서는 여전히 BMS 확정거리 대비 차이가 크다. 이는 최단 도로거리와 실제 버스 운행거리/BMS 확정거리의 기준 차이, 링크 매칭 차이, 방향성/노선 경유 링크 미반영 가능성을 시사한다.

## 9. 현재 상태 평가

강점은 실제 데이터 기반 실험, Projection Point 개선 방향, Dijkstra 경로 CSV/HTML 시각화다. 한계는 SRS 부재, 하드코딩된 실험 범위, UTF-16 requirements, KDTree 미사용, 양방향 그래프 처리, 표본 부족, 자동 테스트 부재다.

## 10. 다음 단계

코드 수정 전에 SRS와 데이터 정의서를 먼저 작성하는 것이 좋다. 이후 실험 설정을 파일화하고, 다구간 batch 검증을 수행한 뒤, 방향성/노선 경유 링크/BMS 링크아이디 활용 정책을 결정해야 한다.

