# 팀 지식과 업무 추적

[구현 현황과 남은 일](PROGRESS.md) · [업무 보드](https://github.com/users/cryscham123/projects/4/views/2) · [토론](https://github.com/cryscham123/my_llm_wiki/discussions) · [PR](https://github.com/cryscham123/my_llm_wiki/pulls)

**최소 지지율을 바꾸면 무엇을 다시 확인해야 할까?** [적재 정책](knowledge/K-102.json)의 `minSupportRatio`를 인용한 업무, 정책 전체를 인용한 업무와 그 후속 업무를 찾는다. [팔레트](knowledge/K-103.json)의 폭이나 적재 정책의 간격만 인용한 업무는 독립적으로 진행할 수 있다.

## 어디에 한 번만 기록하나

| 항목 | 기준이 되는 위치 |
| --- | --- |
| 논의와 아이디어 | GitHub Discussions |
| 채택한 결정과 이유 | main에 병합한 PR의 결정 근거와 리뷰 이력 |
| 업무 범위·완료 조건·결과·담당자 | Issue 본문과 Assignees |
| 선행 업무 | Issue의 Relationships → Blocked by |
| 팀의 진행 단계 | Projects의 Status. Issue의 open/closed는 검토 대상 선별에 사용 |
| 원문 위치와 출처 평가 | [sources/](sources/)의 근거 자료 |
| 도메인 지식 | [knowledge/](knowledge/)의 JSON 객체 |
| 도메인 유형·단위·관계 규칙 | [ontology.json](ontology.json) |
| 개인 조사와 제안 초안 | 팀 저장소 밖의 개인 디렉터리 |

GitHub가 제공하는 관계는 필요할 때 조회한다. 그래프와 인용 횟수는 매번 계산한다. 운영 데이터에 이슈 상태나 승인자 사본을 저장하지 않는다.

## 팀에서 쓰는 순서

1. 개인 AI가 기존 출처와 지식, 열린 업무를 검색한다. 가설이나 이견은 Discussions에 남긴다.
2. 새 출처에는 원문 위치와 신뢰 근거를 적는다. 도메인 지식은 [송장 등록표](knowledge/K-101.json)처럼 적용 범위와 날짜, 속성, 근거와 한계를 적어 PR로 제안한다.
3. 하나의 PR에서 여러 결정을 내리면 각각 고유한 짧은 이름을 붙인다. 아래 가상 PR 18번의 첫 결정은 `PR-18/support`로 참조한다. PR의 본문과 리뷰 기록에 이유를 남긴다.

```markdown
## 결정 근거
- support | K-102.minSupportRatio, K-102.centerInSupportHull | 지지 면적과 중심 조건을 함께 검사한다.
- volume | K-103.width, K-103.depth, K-103.maxHeight | 팔레트의 유효 공간으로 활용률을 계산한다.
```

4. Issue의 `## 근거` 아래에 필요한 ID만 적는다. 지지율만 필요하면 `K-102.minSupportRatio`, 해당 결정 전체가 필요하면 `PR-18/support`를 사용한다. `K-102`는 정책 전체에 의존한다는 뜻이다.
5. PR 검사에서 영향 후보를 읽고 실제 충돌 여부를 판단한다. 보류가 필요하면 Projects에서 상태를 변경하고 Issue에 원인 PR을 남긴다. 다른 보류 사유가 남아 있는지도 확인한다.

## 도메인 모델

- [K-101](knowledge/K-101.json)은 등록 송장, [K-102](knowledge/K-102.json)는 적재 정책, [K-103](knowledge/K-103.json)은 팔레트다. 정책에서 대상 팔레트로 `appliesTo` 관계를 한 번만 적는다.
- `ontology.json`은 이 프로젝트에서 쓰는 규칙 파일이다. 각 유형의 속성은 모두 필수다. 자료형은 integer, number, boolean, string, strings(중복 없는 문자열 배열)이며 숫자는 단위와 범위를 정할 수 있다. 새 관계에는 출발 유형, 도착 유형, 필수 여부가 필요하다.
- `evidence`는 출처 목록이다. `relations`는 관계명별 대상 ID 배열이다. 공통 관계로 도출(derived_from), 반박(contradicts), 대체(supersedes), 무효화(invalidates)를 지원한다. 새 기록이 기존 기록을 대체해도 기존 ID는 보존한다.
- `impact`는 변경 전 관계도 검토한다. 출처나 적용 범위 변경은 해당 객체의 모든 속성을 확인한다. 특정 속성값만 바뀌면 같은 객체의 다른 속성은 제외한다. 데이터 형식과 필수 관계를 검증해도 내용의 진실성은 별도 검토가 필요하다.
- `usage`는 인용과 도출 경로를 따라 결정과 업무를 한 번씩 집계한다. 반박·대체·무효화·선행 업무는 인용에 포함하지 않는다.

## 실행

프로젝트 루트에서 Python 3.10 이상으로 실행한다. [engine/](engine/)은 현재 디렉터리의 모델과 데이터를 읽는다. 다른 프로젝트에 사용할 때도 이 디렉터리의 프로그램을 외부 경로에서 호출할 수 있다.

```bash
python3 engine/wiki.py lint
python3 engine/wiki.py graph
python3 engine/wiki.py impact K-102.minSupportRatio
python3 engine/wiki.py impact S-001 --demo
python3 -B -m unittest discover -s engine/tests -v
```

로그인한 GitHub CLI가 있으면 아래처럼 Issue와 PR까지 포함할 수 있다. Actions는 읽기 권한으로 PR을 검사한다. API 연결 없이 시험하려면 `--issues`와 `--pulls`에 [테스트 데이터](engine/tests/fixtures/booking/)와 같은 JSON 배열 파일을 지정한다. 파일 입력에서 `blocked_by`는 GitHub로부터 조회한 같은 저장소의 선행 Issue 번호 배열이다.

```bash
python3 engine/wiki.py impact --base "$(git merge-base origin/main HEAD)" --github cryscham123/my_llm_wiki
python3 engine/wiki.py usage S-101 S-102 --github cryscham123/my_llm_wiki
python3 engine/wiki.py graph --github cryscham123/my_llm_wiki
```

검토 후보에는 열린 업무만, 활용도에는 완료된 업무도 포함한다. PR 본문의 결정은 main 병합 후 조회된다. 기존 D-번호를 인용한 업무는 Git에서 마지막 결정 문서를 찾아 연결한다. 이때 전체 Git 이력이 필요하다. 작업 이력을 확인하는 영구 링크는 [구현 현황](PROGRESS.md)에 있다.

## 개인 메모에서 공용 제안까지

개인 AI는 해당 프로젝트의 메모와 팀에 공유할 문안을 따로 작성한다. 개인 메모가 들어가는 기본 위치는 `~/.local/share/my_llm_wiki/<소유자>/<저장소>/`다. `XDG_DATA_HOME`을 설정하면 그 아래에 저장한다. GitHub SSH 또는 HTTPS origin을 사용한다. 같은 컴퓨터에서 같은 저장소를 복제하면 개인 영역을 함께 쓴다.

아래는 가상 예시다. 사용자가 공유를 허용한 내용만 초안으로 작성한다. 원문을 자동으로 복사하는 단계는 없다.

```bash
printf '%s\n' '회의 전 개인 추측. 공유하지 않음.' | python3 engine/personal.py save P-001
python3 engine/personal.py list
python3 engine/personal.py show P-001
python3 engine/personal.py prepare P-001 S-901 <<'DRAFT'
# 가상 회의실 운영 지침
## 원문
예시 지침 2조에 회의실 운영 시간은 9시부터 18시까지라고 적혀 있다.
## 출처 평가
기능 확인용 가상 자료다.
DRAFT
python3 engine/personal.py preview P-001 S-901
```

공유 문안을 확인한 뒤 제안 브랜치에서 `python3 engine/personal.py export P-001 S-901 --reviewed 검토코드`를 실행하면 `sources/S-901.md` 한 파일이 생긴다. 기존 파일은 덮어쓰지 않는다. 수정하려면 prepare가 출력한 초안 파일을 편집하고 preview를 다시 실행한다. 커밋·푸시·PR은 별도 단계다.

- 검토 코드는 미리 본 문안이 바뀌었는지 확인한다. 민감 정보 탐지와 사용자 권한 검증은 지원하지 않는다. 내보내기 전에 제목과 링크까지 확인한다.
- 로컬 파일은 평문이다. 디렉터리는 700, 새 파일은 600 권한으로 만든다. 같은 계정으로 동작하는 프로그램은 읽을 수 있다. 개인 메모는 PR이나 공유 로그에 붙여 넣지 않는다.

대상이 K-번호이면 공유 초안에 스키마에 맞는 JSON을 넣는다. 내보내기 시 문서 ID와 저장 위치, 기존 출처와 관계를 검사해 knowledge/에 새 JSON 파일을 만든다.
