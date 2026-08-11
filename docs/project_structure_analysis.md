# KTDB Node-Link Bus Stop Distance Engine

Project Structure Analysis

Version 0.1 - Step 1 baseline review

Author: Codex, 공동 개발자 및 기술 리뷰어

Date: 2026-07-28

---

## 0. 문서 목적

본 문서는 "국토부 KTDB Node-Link 기반 버스 정류장 거리 계산 엔진" 프로젝트의 1단계 산출물이다.

사용자가 지정한 분석 순서는 README, docs, SRS, src, data 구조, output, requirements, git 구조를 먼저 확인하고, 그 다음 Python 코드와 도메인 구현을 분석하는 것이다. 현재 작업 디렉터리에는 Git 저장소 외 프로젝트 파일이 존재하지 않으므로, 본 문서는 현재 확인 가능한 구조를 기준으로 프로젝트 초기 상태를 기록한다.

중요 원칙:

- 기존 거리 정의를 임의로 변경하지 않는다.
- 구현이 없는 항목은 추측하지 않는다.
- SRS와 구현 비교는 구현 파일이 추가된 뒤 수행한다.
- 향후 수정은 기존 설계 철학과 거리 정의를 유지하는 범위에서만 진행한다.

---

## 1. 프로젝트 식별 정보

| 항목 | 내용 |
| --- | --- |
| 프로젝트명 | KTDB Node-Link 기반 버스 정류장 거리 계산 엔진 |
| 로컬 경로 | `/Users/kimeunchan/Documents/codex-pdf-ppt` |
| GitHub 저장소 | `https://github.com/silverchan1027/codex-pdf-ppt` |
| Visibility | Public |
| 기본 브랜치 | `main` |
| 현재 커밋 | `a91dc37 Initial commit` |
| 현재 상태 | 로컬 `main`이 `origin/main`과 동기화됨 |

---

## 2. 현재 파일 구조

현재 분석 시점의 프로젝트 파일 구조는 다음과 같다.

```text
/Users/kimeunchan/Documents/codex-pdf-ppt
├── .git/
├── docs/
│   └── project_structure_analysis.md
├── output/
│   └── pdf/
├── scripts/
│   └── generate_project_structure_pdf.py
└── tmp/
    └── pdfs/
```

분석 시작 시점에는 `.git/` 외 프로젝트 파일이 존재하지 않았다. `docs/`, `output/pdf/`, `scripts/`, `tmp/pdfs/`는 본 1단계 산출물 생성을 위해 추가한 작업 디렉터리이다.

---

## 3. 요청 기준별 확인 결과

| 분석 대상 | 현재 상태 | 판단 |
| --- | --- | --- |
| README | 없음 | 프로젝트 개요와 실행 방법 문서 필요 |
| docs | 본 문서 생성 전 없음 | 도메인/SRS/설계 문서 체계 필요 |
| SRS | 없음 | 요구사항 명세서 작성 또는 제공 필요 |
| src | 없음 | Python 구현 분석 불가 |
| data | 없음 | KTDB Node/Link, 정류장, 노선 입력 데이터 구조 필요 |
| output | 본 문서 생성 전 없음 | 거리 계산 결과물 표준 구조 필요 |
| requirements | 없음 | Python 의존성 정의 필요 |
| git 구조 | 존재 | `main`, `origin/main`, public remote 확인 |

---

## 4. 현재 Git 구조

| 항목 | 내용 |
| --- | --- |
| 저장소 초기화 | 완료 |
| 원격 저장소 | `origin` |
| 원격 URL | `https://github.com/silverchan1027/codex-pdf-ppt.git` |
| 브랜치 | `main` |
| 커밋 이력 | `Initial commit` 1개 |
| 추적 관계 | `main...origin/main` |

현재 Git 구조는 프로젝트 초기 협업을 위한 최소 상태만 갖추고 있다. 이후 소스와 문서가 추가되면 기능 단위 커밋, 태그, 릴리즈, 데이터 버전 관리 정책을 별도로 정의하는 것이 좋다.

---

## 5. 도메인 기준 구조 초안

아래 항목은 사용자가 지정한 핵심 도메인이다. 현재 구현이 없으므로 정의를 확정하지 않고, 향후 SRS와 코드가 채워졌을 때 반드시 비교해야 할 기준 항목으로 기록한다.

| 도메인 | 현재 프로젝트 내 구현 상태 | 향후 확인할 내용 |
| --- | --- | --- |
| Bus Stop | 없음 | 정류장 ID, 좌표계, 정류장명, 노선별 순서 포함 여부 |
| Representative Node | 없음 | 정류장을 대표하는 KTDB 노드 선택 기준 |
| Projection Point | 없음 | 정류장을 링크 위에 투영하는 방식과 생성 조건 |
| Access Distance | 없음 | 정류장에서 네트워크 진입 지점까지의 거리 정의 |
| Network Distance | 없음 | Node-Link 그래프 위 최단거리 정의 |
| Egress Distance | 없음 | 네트워크 이탈 지점에서 목적 정류장까지 거리 정의 |
| Distance Engine | 없음 | 입력, 처리 단계, 결과 생성 책임 |
| BMS Distance | 없음 | BMS 제공 거리와 계산 거리의 관계 |
| Distance Reference | 없음 | 기준거리, 검증거리, 보정거리의 우선순위 |

본 단계에서는 거리 정의를 임의로 확정하지 않는다. 특히 Access/Network/Egress의 합산 방식, Projection Point의 링크 분할 여부, Representative Node 선택 기준은 구현과 SRS가 제공된 뒤 확인해야 한다.

---

## 6. 예상 시스템 구성 - 분석 기준용

구현 파일이 추가되면 다음 구조를 기준으로 검토한다.

```text
input data
  ├── KTDB nodes
  ├── KTDB links
  ├── bus stops
  └── route/sequence or OD pairs

preprocessing
  ├── coordinate normalization
  ├── node/link graph build
  ├── stop-link matching
  ├── projection point generation
  └── representative node assignment

distance engine
  ├── access distance calculation
  ├── network distance calculation
  ├── egress distance calculation
  ├── Dijkstra shortest path
  └── result aggregation

outputs
  ├── distance table
  ├── route/leg distance table
  ├── debug matching table
  └── validation report
```

위 구성은 구현을 요구하거나 변경하는 설계가 아니라, 향후 분석을 누락 없이 수행하기 위한 리뷰 프레임이다.

---

## 7. 2단계 코드 분석 시 확인할 항목

Python 코드가 추가되면 다음 항목을 순서대로 정리한다.

| 분석 항목 | 확인할 세부 내용 |
| --- | --- |
| 전체 실행 흐름 | entrypoint, CLI, config, batch 처리 순서 |
| 각 모듈 역할 | 파일별 책임, 도메인 경계, 입출력 |
| 데이터 흐름 | raw input에서 final output까지 컬럼/객체 이동 |
| 함수 호출 관계 | 주요 함수의 호출 그래프 |
| 거리 계산 알고리즘 | Access + Network + Egress 분해 방식 |
| Projection Point 생성 | 최근접 링크 탐색, 수선의 발, 링크 외부 처리 |
| KDTree 사용 | 인덱싱 대상, 검색 반경, 후보 링크/노드 선택 |
| Dijkstra 사용 | 그래프 방향성, 가중치, 단절 처리, 캐싱 |
| 결과 생성 | 파일 포맷, 컬럼, 정렬, 검증 로그 |

---

## 8. SRS 대 구현 비교 기준

SRS가 제공되면 실제 구현과 다음 형식으로만 비교한다.

| 항목 | 현재 구현 | 목표 설계 | 차이점 |
| --- | --- | --- | --- |
| 거리 정의 | 구현 파일 확인 후 작성 | SRS 기준 작성 | 불일치 여부 |
| Projection Point | 구현 파일 확인 후 작성 | SRS 기준 작성 | 불일치 여부 |
| Representative Node | 구현 파일 확인 후 작성 | SRS 기준 작성 | 불일치 여부 |
| KDTree 후보 탐색 | 구현 파일 확인 후 작성 | SRS 기준 작성 | 불일치 여부 |
| Dijkstra 최단거리 | 구현 파일 확인 후 작성 | SRS 기준 작성 | 불일치 여부 |
| 결과 컬럼 | 구현 파일 확인 후 작성 | SRS 기준 작성 | 불일치 여부 |

구현과 목표 설계가 다른 부분은 즉시 수정하지 않는다. 반드시 현재 구현, 목표 설계, 차이점을 먼저 문서화한 뒤 수정 여부를 사용자와 확인한다.

---

## 9. 현재 결론

현재 프로젝트는 Git/GitHub 초기화가 완료된 초기 저장소 상태이다. 아직 README, SRS, Python 코드, 데이터, 요구사항 파일이 존재하지 않으므로 거리 계산 엔진의 실제 실행 흐름이나 알고리즘 구현은 분석할 수 없다.

다음 단계는 SRS와 실제 Python 소스, 샘플 데이터 또는 데이터 스키마를 저장소에 추가한 뒤 2단계 분석 문서를 작성하는 것이다.

