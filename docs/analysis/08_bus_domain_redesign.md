# EMV Bus Distance Calculator 버스 도메인 재설계안

## 1. 한눈에 보는 결론

이 프로젝트는 “버스 노선의 연속된 두 정류장 사이 거리를 도로망으로 다시 계산하고, 기존 BMS 거리와 비교하는 프로그램”이다.

쉽게 말하면 다음과 같다.

1. `BusRoute`는 버스 한 노선을 뜻한다.
2. `BusStop`은 버스가 서는 장소다.
3. `RouteStopSequence`는 “이 노선에서 이 정류장이 몇 번째인가”를 뜻한다.
4. 이웃한 두 순서를 묶으면 `RouteLeg`, 즉 정류장 사이 한 구간이 된다.
5. 그 구간에는 BMS가 가진 `GISDistance`, `ConfirmedDistance`가 있다.
6. 각 정류장을 KTDB 도로의 `KtdbLink`에 붙인 결과가 `MatchedLink`다.
7. 도로 위에 실제로 찍은 점이 `ProjectionPoint`다.
8. `KtdbNode`와 `KtdbLink`를 따라 최단길을 찾는다.
9. 계산된 값은 `DistanceResult`이고, BMS 값과 함께 비교한다.

가장 중요한 규칙은 다음과 같다.

> A 정류장에서 B 정류장으로 가는 구간의 `GIS거리`와 `확정거리`는 B 정류장 행에 들어 있다.

이 규칙은 `src/distance_comparison.py`의 주석과 구현에서 확인된다. 따라서 거리의 실제 주인은 정류장 자체가 아니라 A→B 구간인 `RouteLeg`로 보는 것이 사람이 이해하기 쉽다.

---

## 2. 실제 자료와 코드에서 확인한 근거

| 구분 | 실제 파일 또는 코드 | 확인한 내용 |
| --- | --- | --- |
| 노선·정류장 순서 원본 | `data/raw/경기도_BMS노선경유정류소정보.csv` | `노선아이디`, `정류장순서`, `정류장아이디`, `GIS거리`, `누적거리`, `확정거리`가 있음 |
| 정류장 원본 | `data/raw/경기도_BMS정류소이력정보.csv` | `이력아이디`, `정류장아이디`, `정류장명`, `X좌표`, `Y좌표`, `링크아이디`, `등록일자`가 있음 |
| KTDB 노드 원본 | `MOCT_NODE.shp/.dbf` | 코드가 `NODE_ID`, `NODE_NAME`, `geometry`를 사용함 |
| KTDB 링크 원본 | `MOCT_LINK.shp/.dbf` | 코드가 `LINK_ID`, `F_NODE`, `T_NODE`, `LENGTH`, 도로 속성, `geometry`를 사용함 |
| 정류장-링크 매칭 | `src/matcher.py` | 정류장마다 가장 가까운 KTDB 링크 하나를 선택하고 `링크매칭거리_m`를 만듦 |
| 투영점 계산 | `src/matcher.py` | 링크 위 점, 투영 비율, F/T 노드까지 부분거리, 투영오차를 계산함 |
| 도로 그래프 | `src/graph_builder.py` | `F_NODE`와 `T_NODE`를 `LENGTH` 가중치로 연결하며 현재 구현은 양방향임 |
| 구간 거리 계산 | `src/shortest_path.py` | 출발 F/T × 도착 F/T의 4개 조합을 비교하여 최소 합계를 선택함 |
| BMS 거리 연결 | `src/distance_comparison.py` | A→B 비교에 B 행의 `GIS거리`, `확정거리`를 사용함 |
| 거리 비교 출력 | `output/projected_distance_comparison.csv` | 출발/도착명, BMS GIS/확정거리, KTDB 최단거리, 차이와 오차율이 있음 |
| 선택 경로 출력 | `output/selected_path_links.csv` | 구간번호와 경로 순서별 KTDB 링크가 기록됨 |

현재 실행 예시는 노선 `208000016`의 순서 68~70을 고른다. 실제 원본에는 순서 68의 GIS/확정거리가 491/490m, 순서 69의 값이 456/460m로 들어 있다. 성락교회→도림마을금고 비교에는 도착 행인 순서 69의 456/460m가 사용되며, 이는 출력 CSV와 일치한다.

---

## 3. 도메인 엔티티 정의표

### 3.1 핵심 엔티티

| 이름 | 아주 쉬운 뜻 | 중요한 속성 | 식별 기준 | 실제 근거 | 설계 상태 |
| --- | --- | --- | --- | --- | --- |
| `BusRoute` | 버스 한 노선 | `route_id`, 노선명(향후) | `route_id` | 노선경유 CSV의 `노선아이디` | 현재는 별도 마스터 없이 ID만 있음 |
| `BusStop` | 버스가 서는 장소 | `stop_id`, 이름, 좌표, BMS 링크 ID | `stop_id` | 정류소이력 CSV | 최신 이력 선택 규칙 필요 |
| `RouteStopSequence` | 한 노선에서 정류장이 놓인 차례 | `route_id`, `sequence_no`, `stop_id`, 누적거리 | (`route_id`, `sequence_no`) | 노선경유 CSV | 현재 코드의 중심 원본 행 |
| `RouteLeg` | 앞 정류장에서 다음 정류장까지의 한 구간 | 시작 순서, 도착 순서 | `route_leg_id` 또는 (`route_id`, `from_sequence_no`, `to_sequence_no`) | 코드가 정렬 후 이웃 행을 한 쌍으로 만듦 | 현재는 명시적 테이블이 아닌 계산 중 행 |
| `RouteLinkDistance` | 한 구간에 붙은 거리값의 공통 껍데기 | 거리 종류, 거리(m), 출처 | (`route_leg_id`, `distance_type`) | BMS 원본과 비교 출력 | 재설계 시 공통 부모 역할 |
| `GISDistance` | BMS GIS가 준 구간거리 | `distance_m` | `route_leg_id` | 도착 순서 행의 `GIS거리` | `RouteLinkDistance`의 종류 |
| `ConfirmedDistance` | BMS가 확정한 구간거리 | `distance_m` | `route_leg_id` | 도착 순서 행의 `확정거리` | `RouteLinkDistance`의 종류 |
| `KtdbNode` | 도로가 만나거나 끊기는 점 | `node_id`, 이름, 위치 | `node_id` | KTDB `NODE_ID` | 링크의 양 끝점 |
| `KtdbLink` | 두 도로 점 사이의 도로 한 조각 | `link_id`, F/T 노드, 길이, 도로명, 모양 | `link_id` | KTDB `LINK_ID` | 현재 그래프의 간선 |
| `MatchedLink` | 정류장에 가장 가깝다고 고른 도로 조각 | 정류장, KTDB 링크, 매칭거리, 실행 ID | `matched_link_id` | `find_nearest_link()` 결과 | 현재 DataFrame 중간 결과 |
| `ProjectionPoint` | 정류장에서 도로 위로 내린 가장 가까운 점 | X/Y, 비율, F/T 부분거리, 오차 | `projection_point_id` | `assign_link_projection()` 결과 | 한 매칭 결과에서 한 점 생성 |
| `DistanceResult` | 프로그램이 계산한 한 구간의 거리 답 | 부분거리 2개, 노드간거리, 총거리, 선택 노드, 경로유형 | `distance_result_id` | `calculate_projected_shortest_paths()` 및 비교 CSV | 실행마다 다시 생기는 결과 |

### 3.2 엔티티별 권장 컬럼

| 엔티티 | 권장 컬럼 | 설명 |
| --- | --- | --- |
| `BusRoute` | `route_id` PK | 원본 `노선아이디`; 현재 코드에서 유일하게 확인된 노선 속성 |
| `BusStop` | `stop_id` PK, `stop_name`, `x_coord`, `y_coord`, `bms_link_id`, `source_history_id`, `source_registered_at` | 좌표는 BMS EPSG:5181로 읽음. “마지막 행” 대신 등록일자 기준 최신 이력 선택 권장 |
| `RouteStopSequence` | `route_id` PK/FK, `sequence_no` PK, `stop_id` FK, `cumulative_distance_m`, `direction_code`, `source_registered_at` | 한 정류장은 여러 노선과 여러 순서에 나올 수 있음 |
| `RouteLeg` | `route_leg_id` PK, `route_id`, `from_sequence_no`, `to_sequence_no` | `to_sequence_no = from_sequence_no + 1`이 기본 규칙 |
| `RouteLinkDistance` | `route_leg_id` PK/FK, `distance_type` PK, `distance_m`, `source_row_sequence_no` | `distance_type`은 `GIS`, `CONFIRMED` 등. 출처 행은 도착 순서 번호 |
| `GISDistance` | `route_leg_id` PK/FK, `distance_m` | 논리 이름. 물리 테이블은 공통 거리표 한 개로 합쳐도 됨 |
| `ConfirmedDistance` | `route_leg_id` PK/FK, `distance_m` | 논리 이름. 0 또는 NULL일 때 오차율 계산 주의 |
| `KtdbNode` | `node_id` PK, `node_name`, `geometry`, `dataset_version` | KTDB 버전이 바뀌면 같은 ID의 위치가 달라질 수 있어 버전 관리 권장 |
| `KtdbLink` | `link_id` PK, `f_node_id` FK, `t_node_id` FK, `length_m`, `road_name`, `road_type`, `road_use`, `geometry`, `dataset_version` | F/T 방향을 보존하되 현재 계산 그래프는 양방향으로 만듦 |
| `MatchedLink` | `matched_link_id` PK, `run_id`, `route_id`, `sequence_no`, `link_id` FK, `match_distance_m`, `match_rank`, `method` | 같은 정류장도 실행·KTDB 버전에 따라 다른 링크에 붙을 수 있음 |
| `ProjectionPoint` | `projection_point_id` PK, `matched_link_id` FK/UQ, `point_x`, `point_y`, `projection_ratio`, `from_distance_m`, `to_distance_m`, `projection_error_m` | 현재 구현에서는 한 `MatchedLink`당 한 점 |
| `DistanceResult` | `distance_result_id` PK, `run_id`, `route_leg_id` FK, `start_projection_point_id` FK, `end_projection_point_id` FK, `start_access_node_id` FK, `end_access_node_id` FK, `start_partial_m`, `network_m`, `end_partial_m`, `total_m`, `path_type`, `status` | `total_m = start_partial_m + network_m + end_partial_m`; 동일 링크는 예외 규칙 |

---

## 4. PK/FK 연결 기준표

| 부모 → 자식 | 부모 PK | 자식 FK | 관계 | 쉬운 설명 | 확인 수준 |
| --- | --- | --- | --- | --- | --- |
| `BusRoute` → `RouteStopSequence` | `route_id` | `route_id` | 1:N | 한 노선에는 정류장 순서가 여러 개 있다 | CSV로 확인 |
| `BusStop` → `RouteStopSequence` | `stop_id` | `stop_id` | 1:N | 한 정류장은 여러 노선에 나올 수 있다 | CSV 구조로 확인 |
| `RouteStopSequence` → `RouteLeg`(출발) | (`route_id`, `sequence_no`) | (`route_id`, `from_sequence_no`) | 1:N | 한 순서가 구간의 출발점이 된다 | 코드로 확인 |
| `RouteStopSequence` → `RouteLeg`(도착) | (`route_id`, `sequence_no`) | (`route_id`, `to_sequence_no`) | 1:N | 바로 다음 순서가 구간의 도착점이 된다 | 코드로 확인 |
| `RouteLeg` → `RouteLinkDistance` | `route_leg_id` | `route_leg_id` | 1:N | 한 구간에 GIS와 확정 등 여러 거리값이 있다 | 재설계 제안 |
| `RouteLeg` → `GISDistance` | `route_leg_id` | `route_leg_id` | 1:0..1 | GIS 거리 하나가 있을 수 있다 | CSV로 확인 |
| `RouteLeg` → `ConfirmedDistance` | `route_leg_id` | `route_leg_id` | 1:0..1 | 확정 거리 하나가 있을 수 있다 | CSV로 확인 |
| `KtdbNode` → `KtdbLink`(F) | `node_id` | `f_node_id` | 1:N | 도로 조각의 시작점 | 코드/KTDB로 확인 |
| `KtdbNode` → `KtdbLink`(T) | `node_id` | `t_node_id` | 1:N | 도로 조각의 끝점 | 코드/KTDB로 확인 |
| `RouteStopSequence` → `MatchedLink` | (`route_id`, `sequence_no`) | (`route_id`, `sequence_no`) | 1:N | 실행할 때마다 이 순서의 정류장을 도로에 붙인다 | 재설계 제안 |
| `KtdbLink` → `MatchedLink` | `link_id` | `link_id` | 1:N | 여러 정류장이 같은 도로 조각에 붙을 수 있다 | 코드로 확인 |
| `MatchedLink` → `ProjectionPoint` | `matched_link_id` | `matched_link_id` | 1:1 | 선택한 도로 위에 점 하나를 만든다 | 현재 코드로 확인 |
| `RouteLeg` → `DistanceResult` | `route_leg_id` | `route_leg_id` | 1:N | 같은 구간도 실행 방법이나 데이터 버전별 답이 생길 수 있다 | 재설계 제안 |
| `ProjectionPoint` → `DistanceResult`(출발) | `projection_point_id` | `start_projection_point_id` | 1:N | 거리 답의 시작 도로점 | 코드 개념으로 확인 |
| `ProjectionPoint` → `DistanceResult`(도착) | `projection_point_id` | `end_projection_point_id` | 1:N | 거리 답의 도착 도로점 | 코드 개념으로 확인 |
| `KtdbNode` → `DistanceResult` | `node_id` | `start/end_access_node_id` | 1:N | 선택된 F 또는 T 접속 노드 | 출력 구조로 확인 |

### 키를 정할 때 지켜야 할 규칙

1. 정류장명은 키로 쓰지 않는다. 이름은 바뀌거나 같을 수 있다.
2. `DistanceResult`를 정류장명으로 조인하지 않는다. 현재 비교 코드는 이름으로 합치지만, 새 설계에서는 `route_leg_id`로 합친다.
3. 정류장 최신 이력은 파일의 마지막 행이 아니라 `등록일자`와 `이력아이디`로 정한다.
4. KTDB ID에는 `dataset_version`을 함께 관리한다. 다른 배포판의 링크를 섞지 않는다.
5. 실행 결과에는 `run_id`, 알고리즘 버전, KTDB 버전, 좌표계 정보를 남긴다.

---

## 5. ERD 재설계 방향

### 5.1 업무 세계와 계산 세계를 나눈다

- 업무 세계: `BusRoute`, `BusStop`, `RouteStopSequence`, `RouteLeg`, BMS 거리
- 도로 세계: `KtdbNode`, `KtdbLink`
- 연결 세계: `MatchedLink`, `ProjectionPoint`
- 결과 세계: `DistanceResult`

이렇게 나누면 “원래 받은 값”과 “프로그램이 만든 값”을 헷갈리지 않는다.

### 5.2 거리는 정류장이 아니라 구간에 붙인다

원본 CSV에서는 거리값이 도착 정류장 행에 있지만, 뜻은 앞 정류장에서 도착 정류장까지의 거리다. 따라서 보고서와 DB에서는 `RouteLeg` 아래에 붙인다. 원본 추적을 위해 `source_row_sequence_no = to_sequence_no`를 저장한다.

### 5.3 논리 모델과 물리 모델을 구분한다

사람이 읽는 논리 모델에는 `GISDistance`, `ConfirmedDistance`를 따로 보여 준다. 실제 DB에서는 다음처럼 공통 표 하나가 더 단순하다.

`RouteLinkDistance(route_leg_id, distance_type, distance_m, source)`

예: `(LEG-001, GIS, 456.0, BMS)`, `(LEG-001, CONFIRMED, 460.0, BMS)`

### 5.4 실행 결과는 원본과 분리한다

`MatchedLink`, `ProjectionPoint`, `DistanceResult`는 계산할 때마다 달라질 수 있다. 원본 마스터에 덮어쓰지 말고 `run_id`로 한 실행을 묶는다.

### 5.5 현재 구현의 한계를 ERD에 숨기지 않는다

- 그래프는 `ONEWAY`를 사용하지 않고 모든 링크를 양방향으로 연결한다.
- BMS `링크아이디`는 일치 여부만 검사하고, 실제 매칭은 가장 가까운 KTDB 링크를 새로 찾는다.
- 대표 노드 방식과 투영점 방식은 비교용으로 함께 존재한다.
- 같은 링크 위 두 정류장은 노드 경로 없이 두 투영 위치의 차이만 사용한다.
- `DistanceResult`의 경로 상세는 `selected_path_links.csv`에 구간번호·경로순서로 따로 출력된다. 운영 DB로 만들 경우 `DistanceResultPathLink` 자식 테이블을 추가하는 것이 좋다.

---

## 6. 보고서에 바로 넣을 수 있는 표 초안

### 표 A. 버스 거리 계산 데이터의 역할

| 데이터 | 무엇을 알려 주나? | 예시 |
| --- | --- | --- |
| 버스 노선 | 어느 버스인가? | 노선 208000016 |
| 노선 정류장 순서 | 몇 번째 정류장인가? | 68번 성락교회, 69번 도림마을금고 |
| 버스 구간 | 어디서 어디까지인가? | 성락교회→도림마을금고 |
| BMS GIS 거리 | GIS가 알고 있던 거리는 얼마인가? | 456m |
| BMS 확정 거리 | 업무에서 확정한 거리는 얼마인가? | 460m |
| KTDB 링크 매칭 | 정류장이 어느 도로에 가장 가까운가? | `LINK_ID`로 연결 |
| 도로 투영점 | 정류장을 도로 위 어디에 찍었나? | 링크 위 X/Y 점 |
| 계산 거리 | 도로망을 따라 계산하면 얼마인가? | 635.63m |
| 비교 결과 | 기존 값과 얼마나 다른가? | 확정거리보다 175.63m 큼 |

### 표 B. 원본값과 계산값 구분

| 종류 | 항목 | 만든 곳 | 바뀌는 때 |
| --- | --- | --- | --- |
| 원본값 | 노선, 정류장, 순서, GIS거리, 확정거리 | 경기도 BMS CSV | 원본 자료가 갱신될 때 |
| 원본값 | KTDB 노드·링크·길이·도로 모양 | KTDB Node-Link | KTDB 버전이 바뀔 때 |
| 계산값 | 최근접 링크, 매칭거리 | `matcher.py` | 실행 조건이나 도로망이 바뀔 때 |
| 계산값 | 투영점, F/T 부분거리 | `matcher.py` | 정류장 좌표나 링크가 바뀔 때 |
| 계산값 | 노드간 최단거리, 총거리 | `shortest_path.py` | 그래프나 알고리즘이 바뀔 때 |
| 계산값 | 차이, 오차율 | `distance_comparison.py` | 비교 대상 거리값이 바뀔 때 |

### 표 C. 거리 계산식

| 상황 | 계산식 | 쉬운 뜻 |
| --- | --- | --- |
| 서로 다른 링크 | 출발 부분거리 + 노드 사이 최단거리 + 도착 부분거리 | 정류장에서 도로 끝까지 가고, 도로망을 지나, 다시 정류장 위치까지 감 |
| 같은 링크 | 두 투영점의 링크 위 위치 차이 | 같은 도로 조각 안에서는 두 점 사이만 잼 |
| 비교 차이 | KTDB 계산거리 - BMS 거리 | 양수면 계산값이 더 길고, 음수면 더 짧음 |
| 오차율 | 차이 ÷ BMS 거리 × 100 | 기존 값과 몇 퍼센트 다른지 표시 |

---

## 7. PM 보고용 요약

현재 코드는 거리 계산 과정은 분명하지만, 데이터가 대부분 DataFrame 중간 컬럼으로만 존재해 업무 개념과 계산 결과가 섞여 있다. 재설계의 핵심은 연속 정류장 두 개를 `RouteLeg`라는 명시적 구간으로 만들고, GIS거리·확정거리·KTDB 계산거리를 모두 그 구간에 연결하는 것이다.

또한 정류장명 대신 ID와 순서로 결과를 연결하고, `run_id`와 KTDB 버전을 남겨야 같은 계산을 다시 확인할 수 있다. 이 구조를 쓰면 “어느 노선의 어느 구간을, 어느 도로 데이터와 어느 계산법으로 계산했는가”를 한 줄로 설명할 수 있다.

## 8. 승인 요청 사항

1. `RouteLeg`를 거리의 중심 엔티티로 승인할지
2. `GISDistance`와 `ConfirmedDistance`를 논리적으로는 분리하되 물리적으로 `RouteLinkDistance` 한 표에 저장할지
3. 계산 결과 추적을 위한 `run_id`와 `dataset_version`을 필수값으로 둘지
4. 향후 경로 상세용 `DistanceResultPathLink`를 정식 엔티티로 추가할지

