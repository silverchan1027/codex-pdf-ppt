# 4. 도메인 모델 분석

## 4.1 핵심 도메인 개념

| 도메인 | 현재 구현상 의미 |
| --- | --- |
| Bus Stop | BMS 정류장 이력의 정류장 ID, 이름, 좌표를 가진 정류장 |
| Route Stop Sequence | 특정 노선 내 정류장 순서와 GIS/누적/확정거리 |
| KTDB Node | Node-Link 도로망의 그래프 노드 |
| KTDB Link | `F_NODE`, `T_NODE`, `LENGTH`, geometry를 가진 도로 링크 |
| Representative Node | 정류장 최근접 Link의 F/T Node 중 정류장에 더 가까운 Node |
| Projection Point | 정류장 좌표를 최근접 Link geometry 위로 투영한 점 |
| Access Distance | 출발 정류장 투영점에서 선택 접속 Node까지의 부분거리 |
| Network Distance | 선택 접속 Node 간 Dijkstra 최단거리 |
| Egress Distance | 도착 접속 Node에서 도착 정류장 투영점까지의 부분거리 |
| BMS Distance | BMS `GIS거리`, `확정거리`; 비교 기준으로 사용 |
| Distance Reference | 현재는 BMS 확정거리/GIS거리와 KTDB 계산거리의 비교표로만 표현 |

## 4.2 Bus Stop

정류장 위치는 `경기도_BMS정류소이력정보.csv`에서 가져온다. `main.py`는 `정류장아이디`, `정류장명`, `링크아이디`, `X좌표`, `Y좌표`를 사용한다.

근거: `src/main.py` 104-142행.

## 4.3 Route Stop Sequence

노선별 정류장 순서는 `경기도_BMS노선경유정류소정보.csv`에서 가져오며, 코드에서는 `노선아이디`, `정류장순서`, `정류장아이디`, `GIS거리`, `누적거리`, `확정거리`를 사용한다.

근거: `src/main.py` 54-95행.

## 4.4 Representative Node

대표 노드는 최근접 Link의 F_NODE/T_NODE 중 정류장 좌표와 직선거리가 더 가까운 쪽이다. 이 방식은 "기존 대표 Node 방식과 비교하기 위해 유지"된다고 주석에 명시되어 있다.

근거: `src/matcher.py` 187-260행.

## 4.5 Projection Point

Projection Point는 Link 내부의 실제 위치를 보존하기 위한 중간 도메인이다. 이 도메인은 정류장 좌표와 도로망 Node 사이의 거리 손실을 줄이는 역할을 한다.

근거: `src/matcher.py` 102-184행.

## 4.6 Access, Network, Egress

현재 구현에서는 별도 클래스나 명시적 도메인 객체가 아니라 결과 컬럼으로 표현된다.

| 개념 | 구현 컬럼 |
| --- | --- |
| Access Distance | `출발부분거리(m)` |
| Network Distance | `NODE간거리(m)` |
| Egress Distance | `도착부분거리(m)` |
| Total Distance | `개선도로거리(m)` |

근거: `src/shortest_path.py` 294-327행.

## 4.7 Distance Engine

엔진은 별도 클래스가 아니라 `main.py`의 순차 orchestration으로 존재한다. 모듈은 나뉘어 있지만 상태와 설정은 함수 인자와 전역 상수에 의존한다.

## 4.8 도메인 모델 평가

현재 도메인 모델은 프로토타입에는 충분하지만, 엔진으로 발전하려면 다음 객체나 스키마가 분리되는 것이 바람직하다.

- `BusStop`
- `RouteSegment`
- `MatchedLink`
- `ProjectionPoint`
- `DistanceBreakdown`
- `DistanceComparison`
- `ExperimentConfig`

단, 이는 향후 설계 논의 항목이며 현재 거리 정의를 바꾸자는 의미가 아니다.

