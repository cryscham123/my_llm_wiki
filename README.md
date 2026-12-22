# my_llm_wiki

팀원이 각자 쓰는 AI로 같은 근거를 읽고, 결정이 바뀔 때 어느 업무를 다시 확인할지 찾는 GitHub 협업 실험이다.

[구현 현황과 남은 일](PROGRESS.md) · [개인 기록 사용법](#개인-메모에서-공용-제안까지) · [관계 정의](#기록과-관계)

## 스마트팩토리 실습으로 확인하기

[실습 보드](https://github.com/users/cryscham123/projects/4/views/2) · [토론](https://github.com/cryscham123/my_llm_wiki/discussions/4) · [검토 기록](https://github.com/cryscham123/my_llm_wiki/pulls?q=is%3Apr) · [검사 결과](https://github.com/cryscham123/my_llm_wiki/actions)

| 물어볼 내용 | 원자료에서 결정까지 | 연결된 실제 업무 |
| --- | --- | --- |
| 12월 7일 송장 수를 바꾸면 무엇을 다시 계산해야 할까? | [S-101](sources/S-101.md) → [K-101](knowledge/K-101.md) → [D-101](decisions/D-101.md) | [등록표 대조](https://github.com/cryscham123/my_llm_wiki/issues/1) · [지역별 집계](https://github.com/cryscham123/my_llm_wiki/issues/2) |
| 팔레트 형상과 지지 조건의 근거는 무엇일까? | [S-102](sources/S-102.md) → [K-102](knowledge/K-102.md) → [D-102](decisions/D-102.md) | [계획 사양](https://github.com/cryscham123/my_llm_wiki/issues/3) |

다음 질문을 개인 AI에 요청하거나 로컬에서 직접 확인한다.

> S-101을 수정할 때 어떤 근거와 업무를 다시 확인해야 해? 변경과 무관한 업무도 하나 골라 이유를 알려 줘.

```bash
python3 tools/wiki.py lint
python3 tools/wiki.py impact S-101
python3 tools/wiki.py impact S-102
```

실제 Issue까지 조회하려면 GitHub 연결을 사용한다. 로컬 명령은 문서 관계만 계산한다. 검토가 필요한 변경은 PR로 제출하고, [검토자 프로필](.github/agents/wiki-reviewer.agent.md)을 지원하는 환경에서는 읽기 전용 검토를 요청할 수 있다.

## 가상 예시로 먼저 해 보기

저장소를 연 AI에게 아래 문장을 요청한다. GitHub에서 파일만 읽을 수 있어도 예시를 따라갈 수 있다.

> AGENTS.md를 읽고 examples/booking에서 강당 승인 지침 S-001이 바뀌면 어떤 업무를 확인해야 하는지 원문부터 설명해 줘. 실제 Issue는 수정하지 마.

로컬에서는 저장소 루트에서 실행한다. Python 3.10 이상과 표준 라이브러리만 쓴다.

```bash
python3 tools/wiki.py lint --demo
python3 tools/wiki.py impact S-001 --demo
python3 tools/wiki.py graph --demo
```

```mermaid
flowchart LR
    S1["S-001 강당 운영 지침"] --> K1["K-001 승인 조건"]
    K1 --> D1["D-001 메일 발송 결정"]
    K1 --> I11["업무 11 · 접수 화면"]
    D1 --> I12["업무 12 · 메일 발송"]
    S2["S-002 검색 기준"] --> I13["업무 13 · 공간 검색"]
```

[가상 예시](examples/booking/)에서 S-001을 변경하면 11번과 12번이 검토 후보가 된다. 검색 업무 13번은 다른 기준을 따른다. 번호는 예시 전용이며 실제 Issue를 만들지 않는다.

## 팀에서 쓰기

| 기록 | 어디에 남기나 | 예시 |
| --- | --- | --- |
| 원자료 | `sources/S-번호.md` | [근거 위치와 인용 구간](examples/booking/sources/S-001.md) |
| 주장 | `knowledge/K-번호.md` | [주장, 적용 조건, 근거](examples/booking/knowledge/K-001.md) |
| 결정 | `decisions/D-번호.md` | [결정, 이유, 근거](examples/booking/decisions/D-001.md) |
| 업무 | GitHub Issues | [업무 양식](.github/ISSUE_TEMPLATE/task.md) |
| 변경 검토 | Pull Requests | [변경안 양식](.github/pull_request_template.md) |

1. **자료 등록** — 공유 가능한 자료를 AI에 제공하고 “AGENTS.md에 따라 기존 기록과 대조하고 출처와 주장을 PR로 올려 줘”라고 요청한다. 원문을 보관할 권한이 없으면 허용된 위치 정보만 쓴다.
2. **업무 등록** — Issues에서 업무 양식을 선택한다. 담당자는 Assignees, 기한과 완료 기준은 본문에 쓴다. `## 근거` 아래에 관련 ID를 적는다. 예를 들면 `D-001`이다.
3. **진행 상태** — 열린 Issue에는 필요에 따라 Ready, In Progress, Blocked 라벨 중 하나를 붙인다. 보드의 Status도 함께 갱신한다. 라벨과 보드의 양방향 자동 동기화는 설정하지 않았다. 완료는 증거를 확인한 뒤 Issue를 닫아 표시한다.
4. **변경 검토** — 자료, 주장, 결정의 변경은 PR로 제출한다. Actions 실행의 Summary에서 관련 Issue를 확인한다. 담당자와 충돌 여부를 판단해 필요한 업무만 보류한다. 승인 또는 기각 후 다시 확인한다.

## 한 번만 기록하는 규칙

파일 이름은 유형 문자와 하이픈, 숫자 세 자리 이상으로 만든다. 첫 줄에는 제목을 쓴다. `## 근거` 아래에 `[S-001](../sources/S-001.md)`처럼 상대 링크를 둔다. 주장은 원자료를, 결정은 주장을 하나 이상 참조한다. 지식 그래프는 링크에서 계산한다. 프로젝트 개요와 보고서는 요청할 때 만든다.

```bash
python3 tools/wiki.py lint
python3 tools/wiki.py graph
python3 -m unittest discover -s tests -v
```

실습 자료는 100번대 ID, 예약 서비스 예시는 001부터 시작하는 독립된 ID를 쓴다. 로컬 업무 조회에는 GitHub Issues API가 반환한 JSON 배열 파일을 `--issues 경로`로 전달한다. PR에서는 워크플로가 열린 Issue를 조회한다.

## 개인 메모에서 공용 제안까지

개인 AI는 해당 프로젝트의 메모와 팀에 공유할 문안을 따로 작성한다. 개인 메모가 들어가는 기본 위치는 `~/.local/share/my_llm_wiki/<소유자>/<저장소>/`다. `XDG_DATA_HOME`을 설정하면 그 아래에 저장한다. GitHub SSH 또는 HTTPS origin을 사용한다. 같은 컴퓨터에서 같은 저장소를 복제하면 개인 영역을 함께 쓴다.

아래는 가상 예시다. 사용자가 공유를 허용한 내용만 초안으로 작성한다. 원문을 자동으로 복사하는 단계는 없다.

```bash
printf '%s\n' '회의 전 개인 추측. 공유하지 않음.' | python3 tools/personal.py save P-001
python3 tools/personal.py list
python3 tools/personal.py show P-001
python3 tools/personal.py prepare P-001 S-901 <<'DRAFT'
# 가상 회의실 운영 지침
## 원문
예시 지침 2조에 회의실 운영 시간은 9시부터 18시까지라고 적혀 있다.
## 출처 평가
기능 확인용 가상 자료다.
DRAFT
python3 tools/personal.py preview P-001 S-901
```

공유 문안을 확인한 뒤 제안 브랜치에서 `python3 tools/personal.py export P-001 S-901 --reviewed 검토코드`를 실행하면 `sources/S-901.md` 한 파일이 생긴다. 기존 파일은 덮어쓰지 않는다. 수정하려면 prepare가 출력한 초안 파일을 편집하고 preview를 다시 실행한다. 커밋·푸시·PR은 별도 단계다.

- 검토 코드는 미리 본 문안이 바뀌었는지 확인한다. 민감 정보 탐지와 사용자 권한 검증은 지원하지 않는다. 내보내기 전에 제목과 링크까지 확인한다.
- 로컬 파일은 평문이다. 디렉터리는 700, 새 파일은 600 권한으로 만든다. 같은 계정으로 동작하는 프로그램은 읽을 수 있다. 개인 메모는 PR이나 공유 로그에 붙여 넣지 않는다.

## 기록과 관계

출처에는 `## 출처 평가`로 작성 주체, 자료 시점과 한계를 적는다. 주장에는 `## 확신 근거`로 주장에 대한 직접 증거, 반례와 적용 범위를 적는다. 검사기는 두 항목의 존재를 확인한다.

| 표현 | 읽는 방향 |
| --- | --- |
| K의 근거에 S 링크 | S가 K를 뒷받침한다 |
| D의 근거에 K 링크 | K가 D의 판단 근거다 |
| `derived_from` | 현재 주장이 다른 주장으로부터 도출됐다 |
| `contradicts` | 현재 출처나 주장이 다른 주장을 반박한다 |
| `supersedes` | 새 기록이 같은 유형의 기존 기록을 대체한다 |
| `invalidates` | 출처가 주장을, 주장이 다른 주장이나 결정을, 결정이 다른 결정을 무효화한다 |

추가 관계는 문서 한 곳에만 쓴다. 예를 들어 새 주장이 기존 주장에 반례를 제시하면 아래처럼 적는다. 같은 폴더는 파일명만, 다른 폴더는 `../knowledge/K-001.md`처럼 적는다.

```markdown
## 관계
- contradicts [K-001](K-001.md) 변경된 조항에서 예외를 확인했다.
```

- `impact`는 근거 변경과 반례·대체·무효화가 영향을 줄 기록을 따라간다. PR은 변경 전 연결까지 대조한다. 기존 문서는 보존한다. 후보가 뜨면 담당자가 충돌 여부를 확인한다.
- Issue에 `## 선행 업무`를 만들고 `- #11` 형식으로 한 줄에 한 건씩 적는다. 계산은 같은 저장소의 열린 업무를 따라간다.
- `usage`는 근거와 도출 경로에서 직접·간접으로 인용한 결정과 업무를 각각 한 번씩 센다. 반박·무효화·대체 관계와 선행 업무는 제외한다. `--issues`에 전달한 JSON 배열에 완료된 업무도 포함하면 과거 활용도까지 집계한다. 입력이 없으면 업무 미조회로 표시한다.

```bash
python3 tools/wiki.py usage S-101
python3 tools/wiki.py usage S-001 --demo
python3 tools/wiki.py graph
```

## 자동화 범위

- [검사 워크플로](.github/workflows/wiki.yml)는 문서 구조, 링크와 예시 테스트를 검사한다. PR에서는 수정한 ID에서 출발해 영향을 받을 수 있는 업무를 표시한다. 삭제한 ID는 연결 검토가 필요해 검사를 중단한다.
- AI의 의미 검토, 담당자 지정, 상태 변경, 승인과 병합은 자동 실행하지 않는다. 이 저장소의 [AI 작업 규칙](AGENTS.md)을 읽을 수 있는 개인 AI와 팀원이 수행한다. 무인 AI 실행이나 유료 모델 키는 설정하지 않았다.
- 팀에 공개할 수 없는 기록은 별도 개인 공간에 둔다. 가상 예시는 `examples/`에만 있고 실제 지식 검사에서 제외된다.
