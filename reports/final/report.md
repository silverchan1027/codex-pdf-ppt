# KTDB Node-Link 기반 버스 정류장 거리 계산 엔진 연구개발 최종보고서

- 프로젝트명: EMV Bus Distance Calculator
- 작성자: 김은찬
- 작성일: 2026-07-28
- 버전: v1.1 (정류장 이력 선택 검증 반영)
- 작성 보조: Codex 활용

## 목차

1. 프로젝트 개요
2. 관련 기술
3. 데이터 분석
4. 도메인 모델
5. 데이터 처리 기준과 거리 계산 흐름
6. 거리 계산 알고리즘
7. 구현
8. 실험
9. 실험 결과
10. 결과 해석
11. 결론

## 1. 프로젝트 개요

본 프로젝트는 KTDB 국가표준 Node-Link 도로망을 이용하여 BMS 버스 정류장 간 거리를 계산하고, BMS에서 제공하는 GIS거리 및 확정거리와 비교하는 연구개발형 프로토타입이다. README는 프로젝트 목표를 KTDB Node-Link 활용, 버스 정류장 거리 계산, Dijkstra 기반 최단경로, 기존 GIS 거리 비교로 제시한다.

### 1.1 연구 배경

버스 정류장 간 거리 산정은 운임, 노선 검증, 운행 분석, 데이터 품질 점검에서 기본 지표가 된다. 단순 직선거리나 정류장 대표 노드 간 거리만으로는 정류장이 링크 중간에 위치하는 실제 상황을 반영하기 어렵다. 본 프로젝트는 정류장을 도로 링크 내부 지점으로 투영한 뒤 도로망 최단거리를 계산하여, 대표 노드 방식의 거리 과대 산정 가능성을 줄이는 방향을 검증한다.

### 1.2 문제 정의

확인된 구현은 노선 `208000016`의 68→70 지정 구간을 중심으로, 앞뒤 67→73 및 확대 범위 60→78까지 검증한다. 핵심 문제는 같은 정류장에 여러 이력 좌표가 있을 때 올바른 위치를 고르고, 그 위치를 실제 버스가 이용할 수 있는 KTDB Link에 연결하는 것이다.

### 1.3 기존 방식의 비교 지점

기존 대표 Node 방식은 정류장과 가까운 F_NODE 또는 T_NODE 하나를 대표점으로 선택한다. 정류장이 Link 중간에 있으면 실제 정류장 위치에서 대표 Node까지의 내부 Link 거리가 사라지거나 과대 반영될 수 있다. 이 프로젝트의 코드도 대표 Node 방식은 개선 전후 비교를 위해 유지한다고 명시한다.

### 1.4 연구 목적과 기대 효과

연구 목적은 Projection Point 기반 거리 산정이 대표 Node 방식보다 BMS 기준거리와 더 가까운 결과를 낼 수 있는지 검토하는 것이다. 기대 효과는 정류장-Link 매칭 품질 확인, 거리 오차 원인 분석, 향후 BMS/KTDB 기반 거리 엔진 설계 기준 확보이다.

## 2. 관련 기술

KTDB는 국가 교통 DB 기반의 표준 Node-Link 도로망 자료로 사용된다. Node-Link는 도로망을 노드와 링크의 그래프로 표현하는 방식이며, 본 구현은 `F_NODE`, `T_NODE`, `LENGTH`를 이용해 NetworkX 그래프를 구성한다. GIS와 GeoPandas는 정류장 좌표와 KTDB Shapefile의 좌표계 변환 및 공간 조인에 필요하다. Projection Point는 정류장 좌표를 도로 링크 위의 가장 가까운 점으로 변환하는 개념이며, Representative Node는 기존 비교 방식으로 유지된다. Dijkstra는 네트워크 최단거리 계산에 사용된다. Folium은 결과를 HTML 지도에서 검토하기 위해 사용된다. KDTree는 요구 기술로 언급될 수 있으나 실제 구현에서는 사용되지 않는다.

## 3. 데이터 분석

### 3.1 사용 데이터

| 데이터 | 위치 | 실제 확인 내용 |
|---|---|---|
| BMS 노선경유정류소 | `data/raw/경기도_BMS노선경유정류소정보.csv` | 노선아이디, 정류장순서, GIS거리, 누적거리, 확정거리 포함 |
| BMS 정류소 이력 | `data/raw/경기도_BMS정류소이력정보.csv` | 동일 정류장의 복수 이력, 링크아이디, X좌표, Y좌표 포함 |
| KTDB Node | `MOCT_NODE.shp` | Node geometry 자료, Git LFS 관리 |
| KTDB Link | `MOCT_LINK.shp` | LINK_ID, F_NODE, T_NODE, LENGTH, ROAD_NAME 등 사용 |
| Output CSV | `output/*.csv` | 거리 비교, 후보 Link 탐색, 18개 구간 이력 선택 검증, 선택 경로 Link |

### 3.2 좌표계와 데이터 흐름

정류장 좌표는 코드에서 `EPSG:5181`로 정의된다. `matcher.py`는 BMS 정류장 좌표를 GeoDataFrame으로 만든 뒤 KTDB Link의 CRS로 변환한다. 그 다음 `sjoin_nearest()`를 통해 최근접 Link를 찾고, Shapely `project()`와 `interpolate()`를 사용해 Link 내부 Projection Point를 생성한다. 이번 검증은 이 단계보다 앞에서 정류장 이력 선택이 잘못되면 최단경로 계산이 정확해도 결과가 크게 틀릴 수 있음을 확인했다.

### 3.3 CSV 원천 테이블 정의

| 논리 테이블 | 원천 파일 | 후보 키 | 주요 컬럼 | 사용 목적 |
|---|---|---|---|---|
| RouteStopSequence | `경기도_BMS노선경유정류소정보.csv` | `노선아이디 + 정류장순서 + 정류장아이디` | 노선아이디, 정류장순서, 정류장아이디, GIS거리, 누적거리, 확정거리 | 노선 내 연속 정류장 구간과 BMS 기준거리 확보 |
| BusStopHistory | `경기도_BMS정류소이력정보.csv` | `정류장아이디 + 이력아이디` | 정류장아이디, 이력아이디, 정류장명, 링크아이디, X좌표, Y좌표 | 복수 위치 후보와 BMS 링크 참조 확보 |
| BmsGisNode | `경기도_BMSGIS정보(노드).csv` | `노드아이디` | 노드아이디, X좌표, Y좌표, 위도, 경도 | BMS GIS 노드 참조 자료 |
| BmsGisLink | `경기도_BMSGIS정보(링크).csv` | `링크아이디` | 시작노드아이디, 종점노드아이디, 링크거리, 도로명 | BMS GIS 링크 참조 자료 |
| KtdbNode | `MOCT_NODE.shp` | `NODE_ID` | NODE_ID, NODE_NAME, geometry | KTDB 도로망 Node 좌표 |
| KtdbLink | `MOCT_LINK.shp` | `LINK_ID` | LINK_ID, F_NODE, T_NODE, LENGTH, ROAD_NAME, geometry | 거리 계산용 도로 Link |

### 3.4 CSV에서 도메인으로 바뀌는 기준

| 원천 컬럼 | 보고서 도메인 이름 | 연결되는 다음 데이터 | 쉬운 설명 |
|---|---|---|---|
| 노선아이디 | BusRoute | RouteStopSequence | 어떤 버스 노선을 볼지 정하는 번호 |
| 정류장순서 | RouteStopSequence | RouteLeg | 정류장이 지나가는 차례 |
| 정류장아이디 | BusStop | BusStopHistory, ProjectionPoint | 같은 정류장을 묶는 기준 번호 |
| X좌표, Y좌표 | StopGeometry | MatchedLink | 정류장이 지도 위 어디에 있는지 나타내는 값 |
| LINK_ID | RoadLink | ProjectionPoint, NetworkGraph | 정류장이 붙을 도로 조각 번호 |
| F_NODE, T_NODE | RoadNode | NetworkGraph | 도로 조각의 양 끝점 |
| LENGTH | LinkLength | DistanceResult | 도로 조각의 길이 |
| GIS거리, 확정거리 | DistanceReference | DistanceComparison | KTDB 계산값과 비교하는 BMS 기준거리 |

## 4. 도메인 모델

본 장은 첨부한 버스 도메인 데이터 정의서의 방식처럼, 이 프로젝트에서 실제로 사용한 버스 거리 계산 도메인을 데이터베이스 컬럼 정의 관점으로 정리한다. 현재 구현은 별도 ORM 클래스가 아니라 DataFrame 컬럼으로 도메인을 표현하므로, 아래 표는 실제 CSV, Shapefile, output 컬럼을 기준으로 작성했다.

![그림 4. 버스 도메인 표준 연결 기준](images/bus_domain_connection.png)

![그림 5. 버스 거리 계산 도메인 ERD](images/bus_domain_erd.png)

### 4.1 도메인 엔티티 정의표

| 엔티티 | Primary Key | Foreign Key / 연결 기준 | 실제 컬럼 | 프로젝트에서 하는 일 |
|---|---|---|---|---|
| BusRoute | 노선아이디 | - | 노선아이디 | 이번 실험에서 208000016 노선을 고르는 기준 |
| BusStopHistory | 정류장아이디 + 이력아이디 | BMS 링크아이디 | 정류장아이디, 이력아이디, 정류장명, X좌표, Y좌표 | 같은 정류장의 위치 후보 기록 |
| SelectedBusStop | 정류장아이디 | BusStopHistory | 정류장명, 선택 X좌표, 선택 Y좌표 | 거리 계산에 실제로 넣는 하나의 정류장 위치 |
| RouteStopSequence | 노선아이디 + 정류장순서 | 정류장아이디 → BusStop | 정류장순서, GIS거리, 누적거리, 확정거리 | 정류장 A 다음에 정류장 B가 온다는 순서표 |
| RoadNode | NODE_ID | - | NODE_ID, geometry | 도로망 그래프에서 점 역할 |
| RoadLink | LINK_ID | F_NODE/T_NODE → RoadNode | LINK_ID, F_NODE, T_NODE, LENGTH, ROAD_NAME, geometry | 두 Node를 잇는 도로 조각 |
| MatchedLink | 정류장아이디 + LINK_ID | BusStop, RoadLink | 링크매칭거리_m, LINK_GEOMETRY | 정류장을 가장 가까운 도로 조각에 붙인 결과 |
| ProjectionPoint | 정류장아이디 + LINK_ID | MatchedLink | 투영점_X, 투영점_Y, 투영점_비율, F_NODE방향_부분거리_m, T_NODE방향_부분거리_m | 정류장 위치를 도로 Link 위 점으로 옮긴 결과 |
| RouteLeg | 출발정류장 + 도착정류장 | RouteStopSequence 연속 2행 | 출발정류장, 도착정류장 | 실제 비교 단위. 예: 성락교회 → 도림마을금고 |
| DistanceResult | 출발정류장 + 도착정류장 | ProjectionPoint 2개, RoadLink | 출발부분거리, NODE간거리, 도착부분거리, 개선도로거리 | KTDB로 계산한 한 구간 거리 |
| DistanceReference | 출발정류장 + 도착정류장 | RouteStopSequence | BMS_GIS거리, BMS_확정거리 | 계산값을 채점할 때 쓰는 기준거리 |

### 4.2 PK / FK 연결 기준표

| 기준 엔티티 | 연결 대상 | 연결 방식 | 관계 | 프로젝트 적용 기준 |
|---|---|---|---|---|
| BusRoute | RouteStopSequence | 노선아이디 | 1:N | 대상 노선 208000016의 정류장 순서를 추출 |
| BusStopHistory | RouteStopSequence | 정류장아이디 | 1:N | 노선 순서 데이터에 같은 정류장의 여러 이력을 연결 |
| SelectedBusStop | MatchedLink | 정류장아이디 + 공간 최근접 | 1:1 | 선택된 정류장 좌표를 KTDB Link와 연결 |
| KtdbLink | KtdbNode | F_NODE, T_NODE | N:1 | Link 양 끝 Node를 그래프 정점으로 사용 |
| KtdbLink | ProjectionPoint | LINK_ID + geometry | 1:N | 정류장 좌표를 Link 내부 투영점으로 변환 |
| ProjectionPoint | DistanceResult | 출발/도착 정류장 | N:1 | Access, Network, Egress 거리 계산의 시작/종료점 |
| DistanceResult | DistanceReference | 출발정류장 + 도착정류장 | 1:1 | KTDB 계산거리와 BMS 기준거리 비교 |

### 4.3 거리 도메인 컬럼 정의

| 거리 개념 | 구현 컬럼 | 의미 |
|---|---|---|
| Access Distance | `출발부분거리(m)` | 출발 정류장 투영점에서 선택 접속 Node까지의 Link 내부 거리 |
| Network Distance | `NODE간거리(m)` | 선택된 출발 Node와 도착 Node 사이의 Dijkstra 최단거리 |
| Egress Distance | `도착부분거리(m)` | 도착 접속 Node에서 도착 정류장 투영점까지의 Link 내부 거리 |
| Total Distance | `개선도로거리(m)` | Access + Network + Egress 합산 결과 |
| BMS Reference | `BMS_GIS거리(m)`, `BMS_확정거리(m)` | KTDB 계산거리와 비교하는 외부 기준 거리 |

## 5. 데이터 처리 기준과 거리 계산 흐름

이 장은 데이터가 어떤 기준으로 선택되고 변환되는지를 정리한다. 핵심은 원천 CSV와 KTDB Shapefile에서 출발한 값이 도메인 테이블과 결과 CSV로 이어지는 과정이다.

| 단계 | 입력 테이블 | 처리 | 출력 테이블/결과 |
|---|---|---|---|
| 1 | RouteStopSequence, BusStopHistory | 대상 노선·순서와 정류장별 복수 이력 후보 구성 | StopHistoryCandidates |
| 2 | StopHistoryCandidates | 유효 링크, 도로 이용 가능성, 노선 연속성으로 위치 선택 | SelectedBusStop |
| 3 | SelectedBusStop, KtdbLink | 좌표계 변환 후 최근접 Link 탐색 | MatchedLink |
| 4 | MatchedLink | Link geometry 내부 투영점 계산 | ProjectionPoint |
| 5 | KtdbLink | F_NODE/T_NODE/LENGTH 기반 그래프 구성 | NetworkGraph |
| 6 | ProjectionPoint, NetworkGraph | F/T Node 조합별 Dijkstra 계산 | DistanceResult |
| 7 | DistanceResult, RouteStopSequence | 계산이 끝난 뒤 BMS 확정거리로 적합성 평가 | DistanceComparison |

![그림 3. 거리 계산 파이프라인](images/distance_pipeline.png)

### 5.1 결과 CSV 정의

| 결과 파일 | 논리 테이블 | 주요 컬럼 | 설명 |
|---|---|---|---|
| `representative_distance_comparison.csv` | RepresentativeDistanceComparison | 출발정류장, 도착정류장, BMS_확정거리, KTDB_최단거리, 오차율 | 대표 Node 방식과 BMS 기준거리 비교 |
| `projected_distance_comparison.csv` | ProjectedDistanceComparison | 출발정류장, 도착정류장, BMS_확정거리, KTDB_최단거리, 오차율 | Projection Point 방식과 BMS 기준거리 비교 |
| `selected_path_links.csv` | SelectedPathLink | 구간번호, PATH_ORDER, LINK_ID, F_NODE, T_NODE, LENGTH, ROAD_NAME | Dijkstra가 선택한 실제 KTDB Link 경로 |
| `candidate_link_exploration.csv` | LinkCandidateEvaluation | 후보순위, LINK_ID, 도로명, 매칭거리, 계산거리, 적합성 | 정류장별 최근접 후보 조합의 민감도 검증 |
| `history_selection_validation.csv` | HistorySelectionValidation | 선택방식, 정류장순서, 계산거리, 적합성, 통과여부 | 60→78 총 18구간 이력 선택 규칙 확대검증 |

과적합 방지 원칙: BMS 확정거리는 이력이나 Link 후보를 고르는 입력값으로 사용하지 않는다. 후보 선택과 KTDB 거리 계산이 모두 끝난 뒤 결과를 채점하는 최종 평가값으로만 사용한다.

## 6. 거리 계산 알고리즘

### 6.1 입력과 정류장 검색

`main.py`는 `TARGET_ROUTE_ID=208000016`, `START_SEQUENCE=68`, `STOP_COUNT=3`을 사용한다. 기존 코드는 정류소 이력 CSV에서 같은 정류장이 여러 번 나오면 파일의 마지막 행을 사용했다. 이번 실험은 유효 링크를 가진 이력 후보와 최근접 Link를 다시 계산해, 입력 좌표 선택이 거리 정확도에 미치는 영향을 분리해 확인했다.

### 6.2 후보 Link 선택과 Projection 생성

후보 Link 선택은 KDTree가 아니라 GeoPandas `sjoin_nearest()`로 수행된다. Projection Point는 Link geometry에 대해 `project()`로 링크 시작점부터의 투영 거리를 구하고, `interpolate()`로 실제 투영 좌표를 생성한다. 이후 투영 비율을 KTDB `LENGTH`에 곱해 F_NODE 방향 부분거리와 T_NODE 방향 부분거리를 계산한다.

### 6.3 Network Graph와 Dijkstra

`graph_builder.py`는 KTDB Link의 `F_NODE`, `T_NODE`, `LENGTH`를 이용해 `nx.DiGraph`를 만든다. 다만 모든 Link를 양방향 edge로 추가하므로 현재 실험은 방향 제약 없는 도로망 최단거리로 해석해야 한다. `shortest_path.py`는 출발/도착 투영점의 F/T Node 조합 4개를 모두 계산하고 최소 총거리를 선택한다.

### 6.4 계산 규칙 표

| 상황 | 계산 방식 | 최종 거리 의미 |
|---|---|---|
| 출발/도착 정류장이 같은 Link | 두 Projection Point의 F_NODE 방향 부분거리 차이 | 동일 Link 내부 이동거리 |
| 출발/도착 정류장이 다른 Link | F_NODE/T_NODE 4개 조합별 Access + Dijkstra + Egress 중 최소값 | Projection 기반 KTDB 최단거리 |
| 대표 Node 방식 비교 | 정류장별 가까운 F/T Node를 대표 Node로 선택 후 Dijkstra | 기존 비교 기준 거리 |
| BMS 비교 | 도착 정류장 행의 GIS거리/확정거리 사용 | 외부 기준 거리와 KTDB 거리 비교 |

### 6.5 처리 비용

정류장 수를 n, Link 수를 L, Node 수를 V, Edge 수를 E라고 하면 최근접 Link 탐색은 GeoPandas 공간 인덱스 구현에 의존한다. 각 연속 정류장 구간은 최대 4회 Dijkstra를 수행한다. NetworkX Dijkstra의 일반적 복잡도는 우선순위 큐 기준 O((E + V) log V)로 볼 수 있으므로, 구간 수가 n-1일 때 최단경로 계산은 최대 O(4(n-1)(E+V)logV) 수준이다. 공간복잡도는 그래프 저장 O(V+E), 입력 GeoDataFrame과 결과 DataFrame 저장 비용이 추가된다.

## 7. 구현

### 7.1 Python 구조와 도메인 적용표

아래 표는 단순한 모듈 목록이 아니라, 각 Python 파일이 어떤 도메인을 만들고 어떤 CSV 결과로 이어지는지 보여준다. 즉 코드 구조를 데이터베이스 관점으로 다시 읽은 표다.

| 모듈 | 담당 도메인 | 입력 데이터 | 처리 내용 | 출력 도메인/CSV |
|---|---|---|---|---|
| `load_data.py` | BusRoute, BusStopHistory, RouteStopSequence, RoadNode, RoadLink | BMS CSV, KTDB Shapefile | 원천 데이터를 분석 가능한 표·공간 데이터로 로딩 | DataFrame, GeoDataFrame |
| `main.py` | RouteLeg, SelectedBusStop | RouteStopSequence + BusStopHistory | 지정 노선·순서 선택과 전체 계산 흐름 실행 | 실험 조건, 거리 결과 CSV |
| `matcher.py` | MatchedLink, ProjectionPoint | SelectedBusStop + RoadLink geometry | 최근접 Link, 투영점, F/T 부분거리 계산 | MatchedLink, ProjectionPoint |
| `graph_builder.py` | NetworkGraph | RoadLink의 F_NODE, T_NODE, LENGTH | Node를 정점, Link를 간선으로 그래프 구성 | NetworkGraph |
| `shortest_path.py` | DistanceResult | ProjectionPoint + NetworkGraph | Access + Dijkstra + Egress 최소값 계산 | DistanceResult |
| `distance_comparison.py` | DistanceReference, DistanceComparison | DistanceResult + BMS 기준거리 | 계산 완료 후 오차율·적합성 평가 | 거리 비교 CSV |
| `path_export.py` | SelectedPathLink | DistanceResult 경로 + RoadLink | 실제 통과 Link를 순서대로 내보냄 | `selected_path_links.csv` |
| `map_visualizer.py` | MapReview | 정류장·투영점·선택 경로 | 사람이 경로와 오매칭을 지도에서 검토 | 지도 HTML |
| `candidate_explorer.py` | LinkCandidateEvaluation | 유효 이력 좌표 + 주변 KTDB Link 후보 | 정류장별 후보 10개 조합과 거리 민감도 탐색 | `candidate_link_exploration.csv` |
| `history_selection_validation.py` | HistorySelectionValidation | 노선 60→78, 이력 선택 규칙, KTDB 그래프 | 18개 구간의 기존/개선 규칙 A/B 검증 | `history_selection_validation.csv` |

### 7.2 구현 기능 요약

| 구현 기능 | 담당 함수 | 산출 컬럼/파일 |
|---|---|---|
| 정류장 GeoDataFrame 생성 | `make_stop_geodataframe()` | KTDB_X, KTDB_Y |
| 최근접 Link 탐색 | `find_nearest_link()` | LINK_ID, F_NODE, T_NODE, 링크매칭거리_m |
| Projection Point 생성 | `assign_link_projection()` | 투영점_X, 투영점_Y, F_NODE방향_부분거리_m, T_NODE방향_부분거리_m |
| 대표 Node 선택 | `assign_representative_node()` | 대표_NODE, 대표_NODE거리_m |
| KTDB 그래프 구성 | `build_graph()` | NetworkX DiGraph |
| Projection 거리 계산 | `calculate_projected_shortest_paths()` | 개선도로거리(m), 경로NODE, 경로유형 |
| BMS 비교 | `compare_bms_ktdb_distances()` | 거리 비교 CSV |

## 8. 실험

실험은 저장소의 결과 CSV를 기준으로 세 단계로 수행했다. 첫째, 지정 68→70의 기존 결과와 이력 선택 개선 결과를 비교했다. 둘째, 앞뒤 67→73 여섯 구간에서 80% 적합성 통과가 이어지는지 확인했다. 셋째, 60→78 총 18구간에서 단순 최신/큰 이력ID 규칙을 전면 적용할 수 있는지 반례를 찾았다.

| 조건 | 값 |
|---|---|
| 대상 노선 | 208000016 |
| 정류장 순서 | 68-70 |
| 지정 검증 | 68→69, 69→70 (2구간) |
| 인접 검증 | 67→73 (6구간) |
| 확대 검증 | 60→78 (18구간) |
| 합격 기준 | 적합성 80% 이상 = 절대 오차율 20% 이하 |
| 기준 거리 사용 | 경로 선택에는 미사용, 계산 종료 후 최종 평가에만 사용 |

지도 디버깅 결과는 Projection Point와 선택된 KTDB 경로 Link가 지도 위에서 어떻게 이어지는지를 검토하는 참고자료로 사용했다. 파란 선은 선택 경로, 번호 마커는 경로 Link 순서, 버스 아이콘은 정류장 위치를 나타낸다.

![그림 12. Projection 경로 지도 디버깅 결과](images/debug_map_capture.png)


## 9. 실험 결과

표 1은 대표님이 지정한 두 구간에서 정류장 이력 선택 개선 전후를 비교한다.

| 구간 | BMS(m) | 기존 계산(m) | 기존 적합성 | 개선 계산(m) | 개선 적합성 |
| --- | --- | --- | --- | --- | --- |
| 68→69 | 460 | 635.63 | 61.82% | 448.01 | 97.39% |
| 69→70 | 810 | 1350.86 | 33.23% | 830.28 | 97.50% |

![그림 13. 거리 비교 그래프](images/experiment_distance_bar_chart.png)

68→69는 635.63m·61.82%에서 448.01m·97.39%로, 69→70은 1,350.86m·33.23%에서 830.28m·97.50%로 개선됐다. 두 구간 모두 목표 적합성 80%를 넘었다. 최근접 1순위 Link끼리 연결한 결과이므로 BMS 거리와 가장 가까운 후보 조합을 사후 선택한 값이 아니다.

### 9.1 앞뒤 인접 구간 검증

| 구간 | BMS(m) | 계산(m) | 적합성(%) | 80% 통과 |
| --- | --- | --- | --- | --- |
| 67→68 | 490.0 | 512.11 | 95.49 | True |
| 68→69 | 460.0 | 448.01 | 97.39 | True |
| 69→70 | 810.0 | 830.28 | 97.5 | True |
| 70→71 | 300.0 | 278.99 | 93.0 | True |
| 71→72 | 320.0 | 289.18 | 90.37 | True |
| 72→73 | 240.0 | 279.65 | 83.48 | True |

67→73의 여섯 구간은 적합성 95.49%, 97.39%, 97.50%, 93.00%, 90.37%, 83.48%로 모두 80%를 통과했다. 지정 두 구간만 우연히 맞은 결과가 아니라 인접한 도로 흐름에서도 개선 효과가 이어졌다.

### 9.2 18구간 확대검증과 반례

| 선택 규칙 | 80% 통과 | 통과율 | 전면 적용 판단 |
|---|---|---|---|
| 기존 파일 마지막 행 | 12/18 | 66.67% | 기존 기준도 일부 실패 |
| 유효 링크 중 최신/큰 이력ID | 8/18 | 44.44% | 전면 적용 불가 |

대표 반례는 75→76이다. BMS 확정거리는 720m지만 단순 최신/큰 이력ID 규칙은 `신월여의지하도로` 계열 Link에 정류장을 붙여 5,871.23m를 계산했다. 좌표상 1~3m로 매우 가까운 도로라도 버스가 실제 이용할 수 없는 지하·고가·평행 도로일 수 있으므로, 이력ID나 최근접 거리 하나만으로 정답을 고를 수 없다.

## 10. 해석

Projection 방식은 정류장이 Node가 아니라 Link 내부에 위치한다는 현실을 반영한다. 그러나 이번 검증에서 더 앞단의 데이터 품질 문제가 확인됐다. 계산기는 선택된 출발점에서 정확히 계산했지만, 기존 코드는 정류소 이력의 마지막 행을 무조건 사용해 지정 구간의 출발점 자체를 잘못 고를 수 있었다.

지정 구간의 정확도 개선은 Node-Link 수를 늘린 결과가 아니다. 같은 KTDB 도로망에서 정류장별 복수 이력을 올바르게 후보화하고 최근접 1순위 Link를 다시 선택한 결과다. 다음 정식 로직은 유효 링크 여부, 도로 이용 가능성, 앞뒤 정류장과의 노선 연속성, BMS GIS Link와의 공간 관계를 함께 평가해야 한다.

BMS 확정거리는 정답지 역할만 한다. 이를 후보 선택 비용함수에 넣으면 해당 구간 숫자에 맞춘 과적합이 발생하므로, 반드시 이력·Link·경로 선택이 끝난 뒤 적합성 채점에만 사용한다.

## 11. 결론

최종 판정은 `지정구간 1차 성공 / 전체 적용 조건부 보류`다. 68→69와 69→70은 각각 97.39%, 97.50%로 목표 80%를 넘었고, 앞뒤 여섯 구간도 모두 통과했다. 따라서 지정 구간의 원인 진단과 개선 방향은 유효하다고 볼 수 있다.

다만 18구간 확대검증에서 최신/큰 이력ID 단순 규칙은 8/18만 통과했고, 지하도로 오매칭이라는 명확한 반례가 나왔다. 그러므로 현재 실험 코드를 `main.py`에 일괄 합치는 것은 승인하지 않는다. 다음 승인 조건은 버스 이용 불가 Link 제외, 노선 순서 전체의 연결성 평가, BMS GIS Link 공간 대조를 결합한 이력 선택 로직을 만들고 별도 검증 구간에서 다시 80% 이상을 확인하는 것이다.

## 부록 A. Git Commit History

- `24cd4b3 docs: update SRS draft and current project work`
- `2a545be feat: implement projected path visualization and Dijkstra path analysis`
- `06e4715 feat: validate KTDB-based bus stop distance calculation`
- `38698d0 feat: build KTDB road graph and shortest path calculation`
- `1a8d0c0 feat: implement KTDB nearest link matching`
- `90b974e feat: implement KTDB link matching prototype`
- `75bcbac Add BMS datasets`
- `2b95c6c Add KTDB Node-Link data using Git LFS`
- `f95d9b7 Initialize project structure`

## 부록 B. 산출물 목록

- Mermaid 원본: `diagrams/*.mmd`
- PlantUML 원본: `plantuml/class_diagram.puml`
- 보고서 이미지: `images/*.png`
- 표 원본: `tables/*.csv`
- 후보 Link 탐색 결과: `tables/candidate_link_exploration.csv`
- 18구간 이력 선택 검증: `tables/history_selection_validation.csv`
- HTML 지도 원본: 분석 대상 저장소 `output/projected_link_matching_map.html`, `output/link_matching_map.html`
