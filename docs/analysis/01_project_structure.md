# 1. 프로젝트 구조 분석

분석 대상: `https://github.com/silverchan1027/EMV-Bus-Distance-Calculator`

로컬 분석 경로: `external/EMV-Bus-Distance-Calculator`

작성일: 2026-07-28

## 1.1 저장소 목적

README는 이 프로젝트를 "KTDB 국가표준 Node-Link를 이용한 버스 정류장 간 거리 계산 테스트 프로그램"으로 정의한다. 명시된 목표는 KTDB Node-Link 활용, 버스 정류장 거리 계산, Dijkstra 기반 최단경로, 기존 GIS 거리 비교다.

## 1.2 최상위 구조

```text
EMV-Bus-Distance-Calculator
├── README.md
├── LICENSE
├── requirements.txt
├── src/
├── data/
│   ├── raw/
│   └── ktdb/[2026-07-01]NODELINKDATA/
└── output/
```

## 1.3 소스 구조

| 파일 | 역할 |
| --- | --- |
| `src/config.py` | 입력 데이터 경로 상수 정의 |
| `src/load_data.py` | BMS CSV와 KTDB Shapefile 로딩, 컬럼/CRS 확인 |
| `src/main.py` | 전체 실험 실행 오케스트레이션 |
| `src/matcher.py` | 정류장 좌표 변환, 최근접 링크 매칭, Projection Point, 대표 노드 계산 |
| `src/graph_builder.py` | KTDB Link 기반 NetworkX 그래프 생성 |
| `src/shortest_path.py` | 대표 노드 방식 및 투영점 방식 Dijkstra 거리 계산 |
| `src/distance_comparison.py` | BMS 거리와 KTDB 계산 거리 비교 |
| `src/path_export.py` | Dijkstra 선택 경로의 Link 속성 CSV export |
| `src/path_visualizer.py` | Dijkstra 경로 Link/Node 시각화 계층 생성 |
| `src/map_visualizer.py` | Folium HTML 지도 생성 |
| `src/utils.py` | 현재 0라인, 미사용 |

## 1.4 데이터 구조

| 위치 | 내용 | 확인 사항 |
| --- | --- | --- |
| `data/raw/경기도_BMS노선경유정류소정보.csv` | 노선별 정류장 순서와 GIS/누적/확정거리 | cp949 인코딩, 14개 컬럼 |
| `data/raw/경기도_BMS정류소이력정보.csv` | 정류장 좌표, 이름, BMS 링크아이디 | cp949 인코딩, 32개 컬럼 |
| `data/raw/경기도_BMSGIS정보(노드).csv` | BMS GIS 노드 | cp949 인코딩, 7개 컬럼 |
| `data/raw/경기도_BMSGIS정보(링크).csv` | BMS GIS 링크 | cp949 인코딩, 5개 컬럼 |
| `data/ktdb/[2026-07-01]NODELINKDATA/MOCT_NODE.*` | KTDB Node Shapefile | Git LFS 관리 |
| `data/ktdb/[2026-07-01]NODELINKDATA/MOCT_LINK.*` | KTDB Link Shapefile | Git LFS 관리 |

대용량 데이터는 `.gitattributes`에서 `*.shp`, `*.dbf`, `*.shx`, `*.prj`, `*.zip`을 Git LFS로 관리하도록 설정되어 있다.

## 1.5 출력 구조

| 파일 | 의미 |
| --- | --- |
| `output/representative_distance_comparison.csv` | 기존 대표 노드 방식 거리 비교 |
| `output/projected_distance_comparison.csv` | Projection Point 개선 방식 거리 비교 |
| `output/distance_comparison.csv` | 과거/기본 거리 비교 결과로 보이며 대표 노드 결과와 동일 |
| `output/selected_path_links.csv` | 개선 방식 Dijkstra 경로를 구성한 KTDB Link 목록 |
| `output/link_matching_map.html` | 대표 노드/초기 방식 지도 |
| `output/projected_link_matching_map.html` | Projection Point 방식 지도 |

## 1.6 의존성 상태

`requirements.txt`는 UTF-16 LE 형식이다. 일반적인 `pip install -r requirements.txt` 사용 시 인코딩 이슈가 날 수 있으므로 확인이 필요하다. README의 라이브러리 목록은 Pandas, GeoPandas, NetworkX, Shapely이며 실제 코드에는 SciPy, Folium도 사용된다.

## 1.7 구조 평가

저장소는 테스트 프로그램으로서는 기능 단위가 비교적 잘 나뉘어 있다. 다만 정식 SRS, README 상세 실행법, 재현 가능한 환경 파일, 테스트 코드, 설정 파일 기반 실험 파라미터가 부족하다.

