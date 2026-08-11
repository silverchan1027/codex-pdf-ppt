# 5. SRS와 실제 구현 비교

## 5.1 SRS 존재 여부

저장소 전체에서 정식 SRS 문서는 확인되지 않았다. `README.md`가 프로젝트 목표를 짧게 설명하고, 코드 주석이 일부 설계 의도를 담고 있다. 따라서 본 비교는 "정식 SRS 대 구현"이 아니라 "README 및 코드 내 명시 목표 대 실제 구현"으로 제한한다.

## 5.2 README 목표 대 구현

| 목표 설계 또는 요구 | 현재 구현 | 차이점 |
| --- | --- | --- |
| KTDB Node-Link 활용 | KTDB Node/Link Shapefile을 GeoPandas로 로딩 | 구현됨 |
| 버스 정류장 거리 계산 | 고정 노선 3개 정류장, 2개 구간 계산 | 부분 구현. 범용 batch 엔진은 아님 |
| Dijkstra 기반 최단경로 | NetworkX `single_source_dijkstra()` 사용 | 구현됨 |
| 기존 GIS 거리 비교 | BMS GIS거리/확정거리와 KTDB 거리 비교 CSV 생성 | 구현됨 |
| SRS 기반 거리 정의 | 정식 SRS 없음 | 비교 불가 |

## 5.3 구현과 목표 설계 차이점

| 항목 | 현재 구현 | 목표 설계로 보이는 방향 | 차이점 |
| --- | --- | --- | --- |
| 실행 대상 | 노선 `208000016`, 순서 68-70 고정 | 다양한 노선/구간 처리 가능 엔진 | 파라미터화 부족 |
| Link matching | `sjoin_nearest()`로 최근접 Link 선택 | BMS Link ID/방향/노선 맥락까지 고려 가능 | 현재는 공간 최근접 중심 |
| KDTree | import만 있고 사용 없음 | 빠른 후보 탐색 또는 공간 인덱싱 | 미구현 또는 제거 필요 |
| Graph direction | 모든 Link를 양방향 edge로 추가 | 도로/버스 진행 방향 반영 가능성 | 방향성 미반영 |
| Projection Point | 구현됨 | 핵심 개선 설계로 보임 | 구현 방향은 명확 |
| Access/Network/Egress | 컬럼 기반 분해 | 명시적 거리 정의 문서 필요 | SRS 부재 |
| BMS Distance | 비교 기준으로 사용 | 검증/보정 기준 정의 필요 | 우선순위 정책 없음 |
| Experiment output | CSV/HTML 생성 | 재현 로그, 메타데이터 포함 가능 | 실험 관리 체계 부족 |

## 5.4 현재 구현에서 명확한 설계 의도

코드 주석상 `calculate_shortest_paths()`는 "기존 대표 NODE 방식"이며 "개선 전·후 결과 비교를 위해 유지"된다. `calculate_projected_shortest_paths()`는 "Link 내부 투영점"을 이용한 개선 도로거리 계산으로 설명된다.

근거: `src/shortest_path.py` 21-29행, 187-205행.

## 5.5 수정 금지 원칙

다음 항목은 SRS가 없는 상태에서 임의로 바꾸면 안 된다.

- BMS `GIS거리`와 `확정거리` 해석
- 정류장 좌표계 `EPSG:5181`
- Projection Point의 Link 내부 비율 계산 방식
- 동일 Link 내부 거리의 절대 차이 처리
- F/T Node 4조합 중 최소 거리 선택
- KTDB `LENGTH`를 weight로 쓰는 방식

## 5.6 결론

정식 SRS 부재가 가장 큰 비교 한계다. 현 구현은 README 목표를 대체로 만족하는 실험 프로토타입이며, "대표 노드 방식의 한계 -> Projection Point 방식 개선 -> BMS 거리와 비교"라는 방향은 코드에서 일관되게 드러난다.

