# KTDB Node-Link Bus Stop Distance Engine

SRS 대 실제 구현 비교 보고서

Version 0.1 - Step 2 comparison baseline

Author: Codex, 공동 개발자 및 기술 리뷰어

Date: 2026-07-28

---

## 0. 비교 목적

본 문서는 "국토부 KTDB Node-Link 기반 버스 정류장 거리 계산 엔진" 프로젝트의 2단계 산출물이다.

요청된 목표는 SRS 문서와 실제 Python 구현을 비교하여 다음 세 가지를 정리하는 것이다.

- 현재 구현
- 목표 설계
- 차이점

현재 저장소에는 SRS 문서와 `src` 구현 파일이 존재하지 않는다. 따라서 본 문서는 실제 알고리즘 일치 여부를 판단하지 않고, 비교 불가 상태를 명확히 기록한다. 모르는 내용을 추측하지 않는 원칙에 따라 거리 정의, Projection Point 생성 방식, KDTree/Dijkstra 사용 방식은 임의로 해석하지 않는다.

---

## 1. 비교 대상 파일 확인 결과

| 대상 | 기대 위치 또는 예시 | 현재 확인 결과 | 비교 가능 여부 |
| --- | --- | --- | --- |
| SRS | `SRS.md`, `docs/SRS.md`, `docs/srs/` 등 | 없음 | 불가 |
| Python source | `src/`, `*.py` 엔진 구현 | `scripts/generate_project_structure_pdf.py`만 존재 | 거리 엔진 구현 비교 불가 |
| README | `README.md` | 없음 | 불가 |
| requirements | `requirements.txt`, `pyproject.toml` 등 | 없음 | 불가 |
| data schema | `data/`, `schemas/`, `docs/data_dictionary` 등 | 없음 | 불가 |
| output spec | `output/` 결과 샘플 또는 명세 | PDF 산출물만 존재 | 거리 결과 비교 불가 |

현재 존재하는 Python 파일은 문서 PDF 생성용 스크립트이며 거리 계산 엔진 구현이 아니다. 따라서 이 파일을 거리 엔진 구현으로 간주하지 않는다.

---

## 2. SRS 대 구현 비교표

| 비교 항목 | 현재 구현 | 목표 설계 | 차이점 |
| --- | --- | --- | --- |
| 전체 실행 흐름 | 거리 계산 엔진 구현 없음 | SRS 미제공 | 비교 불가. entrypoint, CLI, batch 처리 순서 확인 필요 |
| Bus Stop | 구현 없음 | SRS 미제공 | 정류장 ID, 좌표계, 입력 컬럼 기준 확인 필요 |
| Representative Node | 구현 없음 | SRS 미제공 | 대표 노드 선택 기준 확인 필요 |
| Projection Point | 구현 없음 | SRS 미제공 | 링크 위 투영 방식, 링크 외부 투영 처리, 생성 조건 확인 필요 |
| Access Distance | 구현 없음 | SRS 미제공 | 정류장-네트워크 진입 거리 정의 확인 필요 |
| Network Distance | 구현 없음 | SRS 미제공 | Node-Link 그래프 최단거리 정의 확인 필요 |
| Egress Distance | 구현 없음 | SRS 미제공 | 네트워크 이탈 지점-목적 정류장 거리 정의 확인 필요 |
| Distance Engine | 구현 없음 | SRS 미제공 | 입력, 처리 단계, 결과 생성 책임 확인 필요 |
| BMS Distance | 구현 없음 | SRS 미제공 | BMS 거리와 계산 거리의 우선순위 및 검증 관계 확인 필요 |
| Distance Reference | 구현 없음 | SRS 미제공 | 기준거리, 검증거리, 보정거리 정의 확인 필요 |
| KDTree 사용 | 구현 없음 | SRS 미제공 | 인덱싱 대상, 후보 검색 반경, 후보 선정 기준 확인 필요 |
| Dijkstra 사용 | 구현 없음 | SRS 미제공 | 그래프 방향성, 가중치, 단절 처리, 캐싱 정책 확인 필요 |
| 결과 생성 | 거리 결과 생성 구현 없음 | SRS 미제공 | 출력 포맷, 컬럼, 오류/검증 로그 기준 확인 필요 |

---

## 3. 현재 구현으로 확인 가능한 사항

현재 구현으로 확인 가능한 것은 프로젝트 산출물 생성 스크립트뿐이다.

| 파일 | 역할 | 거리 엔진 관련성 |
| --- | --- | --- |
| `scripts/generate_project_structure_pdf.py` | 1단계 구조 분석 PDF 생성 | 없음 |
| `docs/project_structure_analysis.md` | 1단계 구조 분석 원본 문서 | 도메인 분석 기준만 포함 |
| `output/pdf/project_structure_analysis.pdf` | 1단계 구조 분석 PDF | 도메인 분석 기준만 포함 |

위 파일들은 거리 계산 로직, KTDB Node-Link 처리, Projection Point, KDTree, Dijkstra, 결과 산출 로직을 포함하지 않는다.

---

## 4. 현재 차이점 요약

현 시점의 차이점은 "구현과 SRS의 불일치"가 아니라 "비교 대상 부재"이다.

| 구분 | 현재 상태 | 의미 |
| --- | --- | --- |
| SRS 부재 | 목표 설계가 문서화되어 있지 않음 | 요구사항 기준으로 구현을 검증할 수 없음 |
| 엔진 구현 부재 | `src` 또는 엔진 Python 코드가 없음 | 실제 알고리즘을 검토할 수 없음 |
| 입력 데이터 부재 | KTDB Node/Link, 정류장, OD/노선 순서 데이터 없음 | 데이터 흐름과 컬럼 매핑 검증 불가 |
| 출력 샘플 부재 | 거리 계산 결과 파일 없음 | 결과 컬럼, 단위, 검증 로직을 확인할 수 없음 |

---

## 5. 수정 금지 항목

다음 항목은 현재 단계에서 임의로 설계하거나 수정하지 않는다.

- 거리 정의
- Access Distance 산식
- Network Distance 산식
- Egress Distance 산식
- Projection Point 생성 방식
- Representative Node 선택 방식
- BMS Distance와 계산 거리의 우선순위
- KDTree 후보 탐색 기준
- Dijkstra 그래프 방향성 및 가중치 기준

이 항목들은 SRS와 실제 구현이 제공된 뒤, 현재 구현/목표 설계/차이점 형식으로 먼저 비교한 다음 수정 여부를 결정한다.

---

## 6. 다음 단계에 필요한 자료

2단계 비교를 실질적으로 완료하려면 다음 자료가 필요하다.

| 우선순위 | 필요 자료 | 이유 |
| --- | --- | --- |
| 1 | SRS 문서 | 목표 설계와 거리 정의의 기준 |
| 2 | `src` Python 구현 | 실제 실행 흐름과 알고리즘 확인 |
| 3 | 입력 데이터 스키마 또는 샘플 | 컬럼, 좌표계, ID 매핑 검증 |
| 4 | 결과 파일 샘플 | 출력 포맷과 거리 단위 검증 |
| 5 | requirements 또는 pyproject | 실행 환경과 의존성 검증 |

---

## 7. 결론

현재 저장소 기준으로는 SRS와 실제 거리 엔진 구현이 모두 존재하지 않아 실질적인 일치/불일치 판단은 할 수 없다.

다만 비교 기준표를 먼저 작성했으므로, SRS와 Python 구현이 추가되면 같은 표에 따라 즉시 다음 항목을 검토할 수 있다.

- 전체 실행 흐름
- 모듈 역할
- 데이터 흐름
- 함수 호출 관계
- 거리 계산 알고리즘
- Projection Point 생성 방식
- KDTree 사용 방식
- Dijkstra 사용 방식
- 결과 생성 과정
