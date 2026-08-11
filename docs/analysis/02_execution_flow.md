# 2. 실행 흐름 분석

## 2.1 Entry Point

실행 진입점은 `src/main.py`의 `main()`이다. 파일 하단에서 `if __name__ == "__main__": main()` 패턴으로 실행된다.

실험 파라미터는 코드 상수로 고정되어 있다.

| 상수 | 값 | 의미 |
| --- | --- | --- |
| `TARGET_ROUTE_ID` | `208000016` | 분석 대상 BMS 노선 |
| `START_SEQUENCE` | `68` | 시작 정류장 순서 |
| `STOP_COUNT` | `3` | 연속 정류장 수 |

근거: `src/main.py` 26-28행.

## 2.2 전체 흐름

```text
load_bms_data()
load_ktdb_data()
select route and stop window
merge stop coordinates
check BMS link IDs against KTDB LINK_ID
find nearest KTDB link
assign projection point on link
assign representative node
build KTDB graph
calculate representative-node shortest paths
calculate projected shortest paths
export selected path links
compare BMS vs KTDB distances
create Folium map
```

근거: `src/main.py` 36-246행.

## 2.3 데이터 로딩

BMS CSV는 `load_bms_data()`에서 네 종류를 모두 읽는다. `read_csv_file()`은 `utf-8-sig`, `cp949`, `euc-kr` 순서로 인코딩을 시도한다. KTDB Shapefile은 `load_ktdb_data()`에서 `geopandas.read_file()`로 읽고, 링크 컬럼과 CRS를 출력한다.

근거: `src/load_data.py` 17-74행.

## 2.4 분석 대상 정류장 선택

`main()`은 전체 노선 중 `노선아이디 == 208000016`인 행을 고르고, `정류장순서` 68-70에 해당하는 세 정류장을 선택한다. 이후 정류장 이력 데이터에서 `정류장명`, `링크아이디`, `X좌표`, `Y좌표`를 병합한다.

근거: `src/main.py` 54-142행.

## 2.5 매칭 및 거리 계산

정류장 매칭은 다음 순서로 진행된다.

| 단계 | 함수 | 설명 |
| --- | --- | --- |
| BMS Link ID 확인 | `check_bms_link_ids()` | BMS 링크아이디가 KTDB LINK_ID에 존재하는지 확인 |
| 최근접 링크 | `find_nearest_link()` | 정류장을 KTDB CRS로 변환 후 최근접 Link 매칭 |
| 투영점 생성 | `assign_link_projection()` | 정류장을 Link 내부 가장 가까운 지점으로 투영 |
| 대표 노드 | `assign_representative_node()` | F_NODE/T_NODE 중 정류장에 가까운 노드 선택 |

근거: `src/main.py` 165-190행, `src/matcher.py`.

## 2.6 결과 생성

결과는 대표 노드 방식과 Projection Point 방식으로 각각 비교 CSV가 생성된다. Projection 방식은 별도로 Dijkstra 경로의 Link 목록과 Folium HTML 지도를 저장한다.

근거: `src/main.py` 200-246행.

## 2.7 실행 흐름 평가

현재 흐름은 단일 고정 실험에는 충분하지만, 엔진으로 일반화되려면 다음 구조가 필요하다.

- CLI 또는 config 파일 기반 파라미터화
- 전체 노선/다중 구간 batch 실행
- 재현 로그와 실행 메타데이터 저장
- 입력 데이터 버전/좌표계 명시
- 예외 발생 시 부분 결과와 원인 기록

