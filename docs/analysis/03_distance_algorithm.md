# 3. 거리 계산 알고리즘 분석

## 3.1 알고리즘 개요

현재 구현은 두 가지 거리 계산 방식을 비교한다.

| 방식 | 설명 |
| --- | --- |
| 대표 노드 방식 | 각 정류장의 최근접 Link 양 끝점 중 가까운 Node를 대표 Node로 선택하고, 대표 Node 간 Dijkstra 거리 계산 |
| Projection Point 방식 | 정류장을 Link 내부로 투영하고, 출발/도착 Link 양 끝 Node 조합 4개를 비교해 최소 거리 선택 |

## 3.2 최근접 Link 매칭

정류장 좌표는 `EPSG:5181`로 해석된다. `make_stop_geodataframe()`은 `X좌표`, `Y좌표`를 숫자로 변환한 뒤 `points_from_xy(valid_stops["Y좌표"], valid_stops["X좌표"])`로 Point를 만든다. 이후 KTDB Link CRS로 변환한다.

최근접 Link 탐색은 `gpd.sjoin_nearest()`를 사용한다. 결과 거리 컬럼은 `링크매칭거리_m`이다.

근거: `src/matcher.py` 17-31행, 66-71행.

## 3.3 Projection Point 생성 방식

`assign_link_projection()`은 정류장 Point를 최근접 Link geometry 위에 투영한다.

계산 절차:

1. `link_geometry.project(stop_point)`로 Link geometry 시작점부터 투영점까지의 geometry 거리 계산
2. `link_geometry.interpolate(projected_geometry_distance)`로 투영점 좌표 생성
3. `projection_ratio = projected_geometry_distance / geometry_length`
4. KTDB `LENGTH` 속성이 유효하면 이를 유효 Link 길이로 사용
5. `F_NODE방향_부분거리_m = 유효_LINK길이_m * 투영점_비율`
6. `T_NODE방향_부분거리_m = 유효_LINK길이_m - F_NODE방향_부분거리_m`
7. `투영오차_m = stop_point.distance(projected_point)`

근거: `src/matcher.py` 102-184행.

## 3.4 대표 Node 방식

`assign_representative_node()`는 최근접 Link의 `F_NODE`, `T_NODE` 좌표를 KTDB Node에서 찾아 정류장 좌표와의 직선거리를 계산한다. 더 가까운 쪽을 `대표_NODE`로 선택한다.

근거: `src/matcher.py` 187-260행.

대표 노드 방식의 최단거리는 `calculate_shortest_paths()`에서 연속 정류장 pair의 대표 Node 간 `nx.single_source_dijkstra()`로 계산된다.

근거: `src/shortest_path.py` 21-116행.

## 3.5 Projection Point 방식

서로 다른 Link 위의 두 정류장에 대해서는 다음 4개 조합을 계산한다.

| 조합 | 의미 |
| --- | --- |
| F_NODE -> F_NODE | 출발 투영점에서 F_NODE로 접속, 도착 F_NODE에서 도착 투영점으로 접근 |
| F_NODE -> T_NODE | 출발 F_NODE 접속, 도착 T_NODE 접근 |
| T_NODE -> F_NODE | 출발 T_NODE 접속, 도착 F_NODE 접근 |
| T_NODE -> T_NODE | 출발 T_NODE 접속, 도착 T_NODE 접근 |

총거리는 다음과 같다.

```text
출발부분거리 + Dijkstra NODE간거리 + 도착부분거리
```

코드는 유효 후보 중 `개선도로거리(m)`가 가장 작은 후보를 선택한다.

근거: `src/shortest_path.py` 187-360행.

## 3.6 동일 Link 처리

두 정류장이 같은 `LINK_ID`에 매칭되면 Dijkstra를 사용하지 않고, 두 투영점의 `F_NODE방향_부분거리_m` 차이의 절대값을 내부 이동거리로 사용한다. 현재 그래프가 양방향이므로 방향 제약은 적용하지 않는다.

근거: `src/shortest_path.py` 144-184행.

## 3.7 그래프와 Dijkstra

`build_graph()`는 KTDB Link의 `F_NODE`, `T_NODE`, `LENGTH`만 사용해 `nx.DiGraph`를 만든다. 하지만 각 Link를 양방향 edge로 추가하므로 실제로는 방향 제약이 없는 양방향 도로망처럼 동작한다.

근거: `src/graph_builder.py` 50-77행.

## 3.8 KDTree 사용 방식

`src/load_data.py`에서 `from scipy.spatial import cKDTree`가 import되지만 실제 호출은 없다. 현재 최근접 Link 탐색은 KDTree가 아니라 GeoPandas `sjoin_nearest()` 기반이다.

근거: `src/load_data.py` 5행, `src/matcher.py` 66-71행.

## 3.9 알고리즘 평가

Projection Point 방식은 대표 노드 방식의 과대 산정 문제를 줄이려는 설계 방향이 분명하다. 다만 방향성, 버스 실제 주행 링크, 회전 제한, BMS 링크아이디 활용 여부는 아직 제한적이다.

