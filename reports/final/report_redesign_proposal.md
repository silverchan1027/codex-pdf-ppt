# 교수님 제출용 최종보고서 재구성안

- 대상 문서: `reports/final/report.md`, `report.docx`, `report.pdf`
- 보고 체계: 최종 승인 김은찬 대표 / PM 보고
- 편집 목표: 개발 구조 설명보다 연구 문제, 데이터 정의, 처리 근거, 실험 결과가 먼저 읽히는 제출용 기술보고서
- 핵심 원칙: 4장은 데이터 정의서, 5장은 데이터 변환 흐름, 7장은 구현 추적성에 집중한다.

## 1. 새 목차

1. 프로젝트 개요
   1. 연구 배경
   2. 문제 정의
   3. 연구 목적과 범위
   4. 기대 효과
2. 관련 기술 및 선행 방식
   1. KTDB Node-Link
   2. 좌표계와 공간 매칭
   3. Projection Point
   4. Dijkstra 최단경로
   5. 기존 Representative Node 방식의 한계
3. 입력 데이터 분석
   1. BMS 원천 CSV
   2. KTDB Node/Link Shapefile
   3. 좌표계 및 품질 확인
   4. 분석 대상 노선과 정류장 범위
4. 도메인 모델 및 데이터 정의
   1. 전체 ERD
   2. 엔티티별 PK/FK 요약
   3. BMS 노선·정류장 도메인 정의
   4. KTDB 도로망 도메인 정의
   5. 매칭·투영 파생 도메인 정의
   6. 거리 결과·비교 도메인 정의
5. 데이터 처리 및 변환 설계
   1. 입력-처리-출력 파이프라인
   2. 정류장 선택 및 좌표 결합
   3. 최근접 Link 매칭과 Projection 생성
   4. Network Graph 구성
   5. 거리 결과와 출력 CSV 매핑
   6. 데이터 품질·예외 처리 기준
6. 거리 계산 알고리즘
   1. 동일 Link 계산
   2. 서로 다른 Link 계산
   3. F/T Node 조합과 Dijkstra
   4. Access·Network·Egress 합산
   5. 계산 복잡도와 제약
7. 구현 및 추적성
   1. Python 모듈별 데이터 입출력 구조
   2. 핵심 함수와 산출 컬럼
   3. 요구사항-도메인-구현-결과 추적표
8. 실험 설계
9. 실험 결과
10. 결과 해석 및 한계
11. 결론 및 향후 과제
부록 A. Git Commit History
부록 B. 산출물 목록
부록 C. 전체 컬럼 사전

### 편집 판단

- 기존 3장의 CSV 테이블 정의와 데이터 관계도는 4장으로 이동한다.
- 기존 4장의 개발 개념 설명은 엔티티·컬럼 정의로 구체화한다.
- 기존 5장은 같은 데이터를 다시 설명하지 않고 변환 규칙과 출력 계보만 다룬다.
- 패키지·모듈 다이어그램, 클래스 다이어그램 등 개발자 전용 그림은 본문에서 제외한다.
- 코드 파일 목록은 그림이 아니라 7.1 데이터 입출력 표로 제시한다.
- 상세 컬럼이 많아 본문 흐름을 끊는 경우 부록 C로 이동하되, PK/FK와 계산 핵심 컬럼은 4장 본문에 남긴다.

## 2. 4장 재작성안: 도메인 모델 및 데이터 정의

### 4.0 장 도입문

본 장은 버스 운행 데이터와 KTDB 도로망 데이터가 거리 계산 결과로 연결되는 구조를 데이터 정의서 형식으로 설명한다. 구현은 별도 데이터베이스나 ORM 대신 CSV, Shapefile, GeoDataFrame 및 결과 DataFrame을 사용하지만, 각 데이터 집합을 논리 엔티티로 정의하고 식별키, 참조키, 주요 속성 및 생성 시점을 명시하였다. 이를 통해 원천 데이터의 어떤 값이 매칭·투영·최단경로 계산을 거쳐 최종 CSV에 기록되는지 추적할 수 있다.

### 4.1 전체 ERD

ERD는 장 첫 페이지에서 설명문보다 먼저 배치한다. 도판 안에는 다음 9개 엔티티만 남긴다.

- BusRoute
- BusStop
- RouteStopSequence
- KtdbNode
- KtdbLink
- MatchedLink
- ProjectionPoint
- DistanceResult
- DistanceReference

관계선에는 단순 선 대신 `1:N`, `1:1`, `공간 최근접`, `F_NODE/T_NODE`를 직접 표기한다. 엔티티 박스에는 엔티티명, PK, FK, 핵심 속성 2~4개만 넣고 장문의 설명은 표로 분리한다.

### 4.2 엔티티별 PK/FK 요약

| 엔티티 | 구분 | PK 또는 식별 기준 | FK·참조 기준 | 원천/생성 시점 | 도메인 역할 |
|---|---|---|---|---|---|
| BusRoute | 원천 | `노선아이디` | - | BMS 노선 데이터 | 분석 대상 노선 식별 |
| BusStop | 원천 | `정류장아이디` | `링크아이디`는 BMS 참조값 | BMS 정류소 이력 CSV | 정류장 명칭과 좌표 보유 |
| RouteStopSequence | 원천 | `노선아이디 + 정류장순서` | `정류장아이디 → BusStop` | BMS 노선경유정류소 CSV | 노선 내 정류장 순서와 BMS 거리 보유 |
| KtdbNode | 원천 | `NODE_ID` | - | KTDB Node Shapefile | 도로망 그래프 정점 |
| KtdbLink | 원천 | `LINK_ID` | `F_NODE/T_NODE → KtdbNode.NODE_ID` | KTDB Link Shapefile | 도로망 그래프 간선 |
| MatchedLink | 파생 | `정류장아이디 + LINK_ID` | `정류장아이디 → BusStop`, `LINK_ID → KtdbLink` | 최근접 공간 조인 후 | 정류장과 계산용 Link 연결 |
| ProjectionPoint | 파생 | `정류장아이디 + LINK_ID` | `MatchedLink` 참조 | Link geometry 투영 후 | Link 내부의 보정된 정류장 위치 |
| DistanceResult | 결과 | `출발정류장 + 도착정류장` | 출발·도착 ProjectionPoint, 경로 KtdbLink | 최단경로 계산 후 | KTDB 기반 구간 거리 보유 |
| DistanceReference | 비교 | `출발정류장 + 도착정류장` | `RouteStopSequence` 참조 | BMS 거리 결합 후 | GIS거리·확정거리 비교 기준 |

표 아래에는 다음 해석 문장을 둔다.

> 이 프로젝트의 핵심 연결점은 ProjectionPoint이다. BMS 정류장은 좌표를 통해 KtdbLink에 공간 매칭되고, ProjectionPoint가 정류장 위치를 Link 내부 거리로 변환한다. DistanceResult는 두 ProjectionPoint와 그 사이의 KtdbNode 경로를 결합한 결과이다.

### 4.3 BMS 노선·정류장 도메인 정의

| 엔티티 | 컬럼 | 키 | 데이터형/단위 | Null | 정의 및 사용 기준 |
|---|---|---|---|---|---|
| BusRoute | 노선아이디 | PK | 문자열 | N | 분석 대상 노선을 식별하는 값 |
| BusStop | 정류장아이디 | PK | 문자열 | N | 정류장 식별 및 노선 순서 결합 키 |
| BusStop | 정류장명 | - | 문자열 | Y | 결과표와 지도에 표시하는 명칭 |
| BusStop | X좌표, Y좌표 | - | 실수/좌표 | N | 정류장 GeoDataFrame geometry 생성에 사용 |
| RouteStopSequence | 노선아이디 | PK, FK | 문자열 | N | BusRoute 참조 |
| RouteStopSequence | 정류장순서 | PK | 정수 | N | 연속 구간 생성 기준 |
| RouteStopSequence | 정류장아이디 | FK | 문자열 | N | BusStop 참조 |
| RouteStopSequence | GIS거리 | - | 실수/m | Y | BMS 제공 구간 GIS거리 |
| RouteStopSequence | 누적거리 | - | 실수/m | Y | 노선 누적거리 |
| RouteStopSequence | 확정거리 | - | 실수/m | Y | 최종 비교 기준거리 |

### 4.4 KTDB 도로망 도메인 정의

| 엔티티 | 컬럼 | 키 | 데이터형/단위 | Null | 정의 및 사용 기준 |
|---|---|---|---|---|---|
| KtdbNode | NODE_ID | PK | 문자열 | N | 그래프 정점 식별자 |
| KtdbNode | NODE_NAME | - | 문자열 | Y | 노드 설명용 명칭 |
| KtdbNode | geometry | - | Point | N | 노드 공간 위치 |
| KtdbLink | LINK_ID | PK | 문자열 | N | 링크 식별 및 경로 CSV 참조키 |
| KtdbLink | F_NODE | FK | 문자열 | N | 링크 시작 노드 |
| KtdbLink | T_NODE | FK | 문자열 | N | 링크 종료 노드 |
| KtdbLink | LENGTH | - | 실수/m | N | 그래프 edge weight와 부분거리 산정 기준 |
| KtdbLink | ROAD_NAME | - | 문자열 | Y | 선택 경로 판독용 도로명 |
| KtdbLink | geometry | - | LineString | N | 최근접 매칭과 Projection 계산 대상 |

### 4.5 매칭·투영 파생 도메인 정의

| 엔티티 | 컬럼 | 생성 규칙 | 단위 | 사용 위치 |
|---|---|---|---|---|
| MatchedLink | LINK_ID | 정류장 geometry와 가장 가까운 KtdbLink 선택 | - | Projection 대상 링크 |
| MatchedLink | 링크매칭거리_m | 정류장과 선택 Link 사이 최소거리 | m | 매칭 품질 확인 |
| ProjectionPoint | 투영점_X, 투영점_Y | `geometry.interpolate(geometry.project(stop))` | 좌표 | 지도 표시 및 위치 검증 |
| ProjectionPoint | 투영점_비율 | Link 시작점부터 투영거리 / geometry 길이 | 0~1 | F/T 방향 부분거리 배분 |
| ProjectionPoint | F_NODE방향_부분거리_m | `LENGTH × 투영점_비율` | m | Access 또는 Egress 후보 |
| ProjectionPoint | T_NODE방향_부분거리_m | `LENGTH × (1-투영점_비율)` | m | Access 또는 Egress 후보 |

### 4.6 거리 결과·비교 도메인 정의

| 엔티티 | 컬럼 | 산식/출처 | 단위 | 결과 해석 |
|---|---|---|---|---|
| DistanceResult | 출발부분거리(m) | 출발 ProjectionPoint → 선택 접속 Node | m | Access distance |
| DistanceResult | NODE간거리(m) | 선택 Node 간 Dijkstra 최단거리 | m | Network distance |
| DistanceResult | 도착부분거리(m) | 선택 접속 Node → 도착 ProjectionPoint | m | Egress distance |
| DistanceResult | 개선도로거리(m) | 출발부분거리 + NODE간거리 + 도착부분거리 | m | Projection 기반 KTDB 거리 |
| DistanceResult | 경로NODE | Dijkstra가 선택한 Node 순서 | 목록 | 계산 경로 재현 |
| DistanceReference | BMS_GIS거리(m) | BMS 원천 | m | 외부 GIS 비교값 |
| DistanceReference | BMS_확정거리(m) | BMS 원천 | m | 주 비교 기준값 |
| DistanceReference | 확정거리대비_오차율(%) | `(KTDB-BMS 확정)/BMS 확정×100` | % | 계산 결과 차이 |

## 3. 5장 재작성안: 데이터 처리 및 변환 설계

### 5.0 장 도입문

본 장은 4장에서 정의한 엔티티가 실제 처리 과정에서 어떻게 선택·결합·변환되어 결과 CSV로 저장되는지를 설명한다. 각 단계는 입력 데이터, 적용 규칙, 품질 확인 항목, 출력 도메인을 기준으로 기술한다.

### 5.1 입력-처리-출력 파이프라인

| 단계 | 입력 도메인 | 핵심 키·컬럼 | 처리 규칙 | 품질 확인 | 출력 도메인·파일 |
|---|---|---|---|---|---|
| 1. 대상 선택 | BusRoute, RouteStopSequence | 노선아이디, 정류장순서 | 대상 노선과 연속 정류장 3개 선택 | 순서 중복·누락 | SelectedStops |
| 2. 좌표 결합 | SelectedStops, BusStop | 정류장아이디, X좌표, Y좌표 | 정류장 이력과 inner/left 결합 | 좌표 Null, 중복 이력 | StopGeometry |
| 3. CRS 정규화 | StopGeometry, KtdbLink | geometry, CRS | 정류장 CRS를 Link CRS로 변환 | CRS 미정의·불일치 | ProjectedStopGeometry |
| 4. 최근접 매칭 | ProjectedStopGeometry, KtdbLink | geometry, LINK_ID | `sjoin_nearest()`로 최근접 Link 선택 | 링크매칭거리_m | MatchedLink |
| 5. Link 내부 투영 | MatchedLink | Link geometry, LENGTH | `project()`·`interpolate()`로 투영점과 부분거리 계산 | 투영비율 0~1 | ProjectionPoint |
| 6. 그래프 구성 | KtdbLink | F_NODE, T_NODE, LENGTH | 양방향 DiGraph edge 생성 | Node/Link 참조 무결성 | NetworkGraph |
| 7. 최단거리 | ProjectionPoint, NetworkGraph | F_NODE/T_NODE 부분거리 | 4개 접속 Node 조합 중 최소 합 선택 | 경로 없음·동일 Link | DistanceResult |
| 8. 기준거리 비교 | DistanceResult, RouteStopSequence | 출발·도착 정류장, 확정거리 | BMS GIS/확정거리와 오차 계산 | 0·Null 기준거리 | `projected_distance_comparison.csv` |
| 9. 경로 내보내기 | DistanceResult, KtdbLink | 경로NODE, LINK_ID | 선택 경로 Link 순서를 행 단위 저장 | PATH_ORDER 연속성 | `selected_path_links.csv` |

### 5.2 처리 규칙 서술

1. 대상 정류장은 `노선아이디=208000016`, 시작 순서 68, 정류장 수 3을 기준으로 선택한다.
2. 정류장 좌표는 코드상 `EPSG:5181`로 해석한 뒤 KTDB Link CRS로 변환한다.
3. 최근접 Link는 KDTree가 아니라 GeoPandas `sjoin_nearest()` 결과를 사용한다.
4. ProjectionPoint는 Link geometry의 선형 참조 위치이며, Link의 `LENGTH`를 투영 비율로 분배해 F_NODE·T_NODE 방향 부분거리를 만든다.
5. 서로 다른 Link의 정류장 쌍은 출발 F/T와 도착 F/T의 네 가지 조합을 계산한다.
6. 각 조합의 총거리는 Access + Network + Egress이며 최솟값을 최종 거리로 선택한다.
7. 동일 Link에서는 두 ProjectionPoint 사이의 Link 내부 거리 차이를 사용한다.
8. 현재 그래프는 각 KTDB Link를 양방향 edge로 추가하므로 일방통행 제약은 반영하지 않는다.

### 5.3 결과 CSV 데이터 계보

| 출력 CSV | 레코드 단위 | 입력 도메인 | 핵심 처리 | 주요 출력 컬럼 |
|---|---|---|---|---|
| `representative_distance_comparison.csv` | 연속 정류장 1구간 | BusStop, KtdbLink, NetworkGraph, DistanceReference | 가까운 대표 Node 선택 후 Dijkstra | 출발정류장, 도착정류장, BMS_확정거리, KTDB_최단거리, 오차율 |
| `projected_distance_comparison.csv` | 연속 정류장 1구간 | ProjectionPoint, NetworkGraph, DistanceReference | 4개 접속 조합 중 최소 거리 | 출발부분거리, NODE간거리, 도착부분거리, KTDB_최단거리, 오차율 |
| `selected_path_links.csv` | 선택 경로의 Link 1개 | DistanceResult, KtdbLink | Node 경로를 LINK_ID 순서로 복원 | 구간번호, PATH_ORDER, LINK_ID, F_NODE, T_NODE, LENGTH, ROAD_NAME |

### 5.4 데이터 품질·예외 처리 기준

| 점검 항목 | 이상 조건 | 보고서 표기/처리 기준 |
|---|---|---|
| 정류장 좌표 | X/Y Null 또는 범위 이상 | 매칭 제외 후 정류장 ID 기록 |
| CRS | 원천 CRS 미정의 또는 불일치 | 명시적 CRS 지정·변환 이력 기록 |
| 최근접 Link | 링크매칭거리 임계치 초과 | 결과에 거리값을 남기고 수동 검토 대상으로 분류 |
| 투영 비율 | 0 미만 또는 1 초과 | 계산 오류로 처리 |
| 그래프 연결 | Dijkstra 경로 없음 | 해당 Node 조합 제외, 전 조합 실패 시 구간 실패 |
| 기준거리 | Null 또는 0 | 오차율 미계산, 거리값만 표시 |
| 방향성 | 일방통행 정보 미반영 | 연구 한계에 명시 |

## 4. 7장 재작성안: 구현 및 추적성

### 7.0 장 도입문

본 장은 Python 파일의 이름을 나열하는 대신, 각 모듈이 어느 도메인의 데이터를 입력받아 어떤 변환을 수행하고 어떤 도메인 또는 CSV를 출력하는지 설명한다. 이를 통해 4장의 데이터 정의와 5장의 처리 단계가 실제 코드에 어떻게 대응하는지 확인할 수 있다.

### 7.1 Python 모듈별 데이터 입출력 구조

| 모듈 | 담당 도메인 | 입력 데이터 | 처리 내용 | 출력 도메인·CSV |
|---|---|---|---|---|
| `load_data.py` | 원천 데이터 수집 | BMS 노선경유정류소 CSV, BMS 정류소 이력 CSV, KTDB Node/Link Shapefile | 인코딩·스키마를 적용해 DataFrame/GeoDataFrame으로 로딩 | BusRoute, BusStop, RouteStopSequence, KtdbNode, KtdbLink |
| `matcher.py` | 정류장-도로망 공간 연결 | BusStop 좌표, KtdbLink geometry·LENGTH | CRS 변환, 최근접 Link 탐색, Link 내부 ProjectionPoint 생성, 대표 Node 선택 | MatchedLink, ProjectionPoint, 대표_NODE 관련 파생 컬럼 |
| `graph_builder.py` | KTDB 네트워크 | KtdbLink의 LINK_ID, F_NODE, T_NODE, LENGTH | Link를 Node 간 양방향 weighted edge로 변환 | NetworkGraph(NetworkX DiGraph) |
| `shortest_path.py` | 거리 계산 | ProjectionPoint 또는 대표_NODE, NetworkGraph | 동일 Link 판정, F/T Node 4개 조합 Dijkstra, Access·Network·Egress 합산, 최소 조합 선택 | DistanceResult, 경로NODE, 경로유형 |
| `distance_comparison.py` | 기준거리 비교 | DistanceResult, RouteStopSequence의 GIS거리·확정거리 | 정류장 구간 기준 결합, 차이·오차율 계산 | `representative_distance_comparison.csv`, `projected_distance_comparison.csv` |
| `path_export.py` | 경로 재현 | DistanceResult의 경로NODE, KtdbLink | Node 쌍을 Link와 결합하고 경로 순번 부여 | SelectedPathLink, `selected_path_links.csv` |
| `map_visualizer.py` | 공간 검증 | BusStop, MatchedLink, ProjectionPoint, SelectedPathLink | 정류장·투영점·선택 Link를 Folium 레이어로 시각화 | 디버깅 HTML 지도 |
| `main.py` | 실험 실행 제어 | 설정값, 모든 입력 도메인 | 대상 노선 선택부터 결과 저장까지 단계 순서와 파라미터 제어 | 비교 CSV, 경로 CSV, HTML 지도 |

### 7.2 핵심 함수와 산출 컬럼

| 처리 단계 | 함수 | 입력 핵심 컬럼 | 산출 컬럼/객체 | 검증 포인트 |
|---|---|---|---|---|
| 정류장 공간화 | `make_stop_geodataframe()` | X좌표, Y좌표 | geometry, KTDB_X, KTDB_Y | 좌표·CRS |
| 최근접 Link | `find_nearest_link()` | stop geometry, link geometry | LINK_ID, F_NODE, T_NODE, 링크매칭거리_m | 최근접 거리 |
| 투영점 생성 | `assign_link_projection()` | geometry, LENGTH | 투영점_X/Y, 투영점_비율, F/T 방향 부분거리 | 비율·부분거리 합 |
| 대표 Node | `assign_representative_node()` | F_NODE/T_NODE 방향 거리 | 대표_NODE, 대표_NODE거리_m | 더 가까운 끝점 선택 |
| 그래프 구성 | `build_graph()` | F_NODE, T_NODE, LENGTH | NetworkX DiGraph | edge 수·weight |
| Projection 거리 | `calculate_projected_shortest_paths()` | 두 ProjectionPoint, graph | 개선도로거리(m), 경로NODE, 경로유형 | 4개 조합 최소값 |
| 거리 비교 | `compare_bms_ktdb_distances()` | KTDB 거리, BMS 거리 | 차이, 오차율, 비교 CSV | 기준거리 Null·0 |
| 경로 CSV | 경로 export 함수 | 경로NODE, link_gdf | PATH_ORDER, LINK_ID 등 | 순번·연결성 |

### 7.3 요구사항-도메인-구현-결과 추적표

| 연구 요구 | 관련 도메인 | 구현 모듈 | 확인 산출물 |
|---|---|---|---|
| BMS 정류장을 KTDB 도로망에 연결 | BusStop, KtdbLink, MatchedLink | `matcher.py` | 링크매칭거리_m, 지도 |
| Link 내부 정류장 위치 반영 | ProjectionPoint | `matcher.py` | 투영점 좌표, F/T 방향 부분거리 |
| 도로망 최단거리 계산 | NetworkGraph, DistanceResult | `graph_builder.py`, `shortest_path.py` | KTDB_최단거리, 경로NODE |
| BMS 거리와 비교 | DistanceReference, DistanceResult | `distance_comparison.py` | 비교 CSV, 오차율 |
| 계산 경로 재현 | SelectedPathLink | `path_export.py`, `map_visualizer.py` | 경로 Link CSV, HTML 지도 |

## 5. 표 디자인 기준

### 5.1 공통 스타일

| 항목 | 적용 기준 |
|---|---|
| 본문 용지 | A4 세로, 좌우 여백 18~20 mm |
| 본문 글꼴 | 맑은 고딕 또는 Apple SD Gothic Neo, 10~10.5 pt |
| 표 글꼴 | 8.5~9 pt, 최소 8 pt 미만 금지 |
| 표 제목 | 표 위, `표 4-1. 엔티티별 PK/FK 요약` 형식, 9 pt 굵게 |
| 표 출처·주석 | 표 아래, 8 pt 회색 |
| 헤더 | 짙은 남색 글자 또는 남색 배경+흰 글자 중 한 방식만 문서 전체에 적용 |
| 본문 행 | 흰색 기본, 복잡한 표만 아주 옅은 청회색 교차 음영 |
| 테두리 | 외곽 0.75 pt, 내부 0.25~0.5 pt; 검은색 굵은 전체 격자 금지 |
| 셀 여백 | 상하 2.0~2.5 mm, 좌우 2.0 mm |
| 정렬 | 키·구분·단위·Null은 가운데, 컬럼명·설명은 왼쪽 |
| 행 분할 | 한 행이 페이지 사이에서 나뉘지 않도록 설정 |
| 헤더 반복 | 2페이지 이상 표는 매 페이지 첫 행 반복 |

### 5.2 표 유형별 열 너비

| 표 유형 | 권장 열 비율 |
|---|---|
| PK/FK 요약 6열 | 14% / 9% / 19% / 22% / 16% / 20% |
| 컬럼 정의 6열 | 13% / 16% / 9% / 14% / 8% / 40% |
| 처리 파이프라인 6열 | 9% / 15% / 17% / 25% / 14% / 20% |
| Python 구조 5열 | 13% / 17% / 22% / 28% / 20% |
| 추적표 4열 | 25% / 24% / 24% / 27% |

### 5.3 가로 페이지 적용 기준

- 6열 이상이면서 설명 열이 2개 이상인 표는 가로 페이지를 사용한다.
- 4장 PK/FK 요약, 4장 컬럼 정의, 5장 파이프라인, 7.1 Python 구조표는 가로 페이지 우선 대상이다.
- 글자를 8 pt 미만으로 줄여 세로 페이지에 욱여넣지 않는다.
- 표가 여러 페이지로 이어질 때 열 순서와 너비를 유지하고 제목에 `(계속)`을 붙인다.

## 6. 이미지 배치 기준

### 6.1 본문에 유지할 이미지

| 이미지 | 위치 | 크기 | 배치 목적 |
|---|---|---|---|
| 전체 ERD | 4.1 첫 페이지 | 가로 페이지 유효영역의 90~95% | 데이터 관계를 장의 핵심 도판으로 제시 |
| PK/FK 요약표 | ERD 다음 페이지 | 가로 전폭 | ERD의 관계선을 텍스트 기준으로 해석 |
| 거리 계산 파이프라인 | 5.1 | 가로 80~90% | 입력-변환-출력 순서를 시각화 |
| 지도 디버깅 캡처 | 8장 실험 설계 또는 9장 결과 | 세로 페이지 폭 70~80% | 선택 경로의 공간적 타당성 확인 |
| 거리 비교 그래프 | 9장 결과표 직후 | 세로 페이지 폭 85~90% | 대표 Node와 Projection 결과 비교 |

### 6.2 본문에서 제외할 이미지

- package diagram
- module dependency diagram
- class diagram
- 소스 디렉터리 구조도
- 함수 호출만 표현한 개발자용 sequence diagram

필요하면 부록 또는 저장소 산출물 목록에서 파일명만 언급한다.

### 6.3 ERD 세부 기준

- 해상도: 인쇄 기준 최소 200 dpi, 권장 300 dpi.
- 엔티티명: 12~14 pt 상당, PK/FK: 9~10 pt 상당.
- BMS 도메인, KTDB 도메인, 계산 파생 도메인은 색 3개로 구분하되 채도는 낮춘다.
- 그림 자체에 긴 설명문을 넣지 않는다.
- 연결선 교차를 최소화하고 화살표 머리와 카디널리티가 겹치지 않게 한다.
- 그림 캡션은 아래에 두고, 본문에서 반드시 `그림 4-1`로 먼저 참조한다.
- ERD를 6.2 inch 폭으로 축소해 작은 글씨가 되는 현재 방식은 중단하고 가로 전폭으로 배치한다.

### 6.4 캡처 이미지 기준

- 브라우저·OS 크롬은 가능한 한 잘라내고 분석 영역만 남긴다.
- 지도 캡처에는 범례, 정류장명, 경로 색 의미가 보이게 한다.
- 화면 캡처의 작은 글자가 본문 100% 확대에서 읽히지 않으면 별도 확대 인셋을 추가한다.
- 캡션은 이미지의 관찰 사실을 설명하며, 구현 과정 설명을 반복하지 않는다.

## 7. PDF 가독성 체크리스트

### 구조와 페이지

- [ ] 표지, 목차, 본문, 부록의 페이지 번호가 연속적이다.
- [ ] 목차의 장·절 제목과 실제 제목이 일치한다.
- [ ] 장 제목은 새 페이지에서 시작한다.
- [ ] 빈 페이지나 페이지 하단의 과도한 공백이 없다.
- [ ] 제목만 페이지 하단에 남고 본문이 다음 페이지로 넘어가는 구간이 없다.

### 글자와 한글

- [ ] 모든 한글이 깨짐 없이 렌더링된다.
- [ ] 본문은 100% 확대에서 무리 없이 읽힌다.
- [ ] 표 글자가 8 pt 미만으로 축소되지 않았다.
- [ ] 코드명·CSV명·컬럼명의 밑줄과 괄호가 줄 끝에서 잘리지 않는다.
- [ ] 영문·숫자·한글의 기준선과 자간이 어색하지 않다.

### 표

- [ ] 표 제목과 표가 같은 페이지에 붙어 있다.
- [ ] 표 머리글이 다음 페이지에 반복된다.
- [ ] 셀 텍스트가 테두리에 붙거나 잘리지 않는다.
- [ ] 한 행이 페이지 경계에서 분할되지 않는다.
- [ ] 열 너비가 내용 중요도에 맞고 동일 너비로 강제되지 않았다.
- [ ] PK, FK, 단위, Null 등의 짧은 값이 가운데 정렬되어 있다.
- [ ] 긴 설명 열은 왼쪽 정렬되고 줄 간격이 충분하다.
- [ ] 가로 표의 회전 방향과 페이지 번호 방향이 일관된다.

### 그림

- [ ] ERD의 PK/FK가 100% 확대에서 읽힌다.
- [ ] ERD 관계선과 `1:N`, `1:1` 표기가 겹치지 않는다.
- [ ] 그림이 픽셀화되지 않고 선과 글자가 선명하다.
- [ ] 그림 번호가 장 번호 기반으로 연속적이다.
- [ ] 모든 그림은 본문에서 먼저 언급된 뒤 배치된다.
- [ ] 캡션과 그림이 서로 다른 페이지로 갈라지지 않는다.
- [ ] 지도 캡처에서 범례와 주요 정류장명이 식별된다.

### 내용 일관성

- [ ] 4장의 엔티티명과 5장·7장의 도메인명이 동일하다.
- [ ] `정류장아이디`, `NODE_ID`, `LINK_ID`의 표기가 문서 전체에서 일관된다.
- [ ] Projection Point, Representative Node, Access/Network/Egress 용어를 첫 등장 시 정의했다.
- [ ] `양방향 그래프`, `일방통행 미반영`, `sjoin_nearest 사용` 한계가 명시돼 있다.
- [ ] 결과 표의 거리·오차율 값이 원본 CSV와 일치한다.
- [ ] 그림·표·본문의 실험 대상 노선과 정류장 순서가 일치한다.

### 최종 렌더 검수

- [ ] DOCX를 PDF로 변환한 최종 파일을 다시 PNG로 렌더링했다.
- [ ] 모든 페이지를 100% 확대 기준으로 육안 검수했다.
- [ ] 표·그림이 많은 4장, 5장, 7장은 150% 확대에서도 별도 확인했다.
- [ ] 페이지별 잘림, 겹침, 검은 사각형, 대체 글꼴, 흐린 이미지가 없다.
- [ ] 수정 후 DOCX와 PDF의 수정일·버전 표기가 일치한다.

## 8. 반영 우선순위

1. 7.1 Python 구조표를 5열 데이터 입출력 표로 교체한다.
2. 4장 첫 페이지에 큰 ERD를 배치하고 다음 페이지에 PK/FK 요약표를 전폭으로 배치한다.
3. 4장의 엔티티·컬럼 정의를 데이터 정의서 형식으로 통일한다.
4. 5장을 입력-처리-출력과 데이터 품질 기준 중심으로 교체한다.
5. 패키지·모듈·클래스 다이어그램을 본문에서 제거한다.
6. 표와 ERD가 작은 글씨로 축소되지 않도록 4장·5장·7장에 가로 페이지를 적용한다.
7. 최종 DOCX/PDF를 렌더링해 위 체크리스트로 전 페이지 검수한다.
