# 공유 지식 시스템

**[3D 지식 그래프 열기](https://cryscham123.github.io/my_llm_wiki/)** · [목표](https://github.com/cryscham123/my_llm_wiki/milestones) · [업무 칸반](https://github.com/users/cryscham123/projects/4/views/2) · [구현 현황](PROGRESS.md) · [토론](https://github.com/cryscham123/my_llm_wiki/discussions) · [변경 제안](https://github.com/cryscham123/my_llm_wiki/pulls)

팀원이 각자 쓰는 AI로 같은 자료를 조회하고, 결정의 근거와 변경에 영향받는 업무를 찾는 도구다. 기본 프로젝트는 이 시스템의 동작과 설계를 기록한다. 스마트팩토리와 공간 예약은 검증용 예제로 분리했다.

## 새 프로젝트 또는 기존 저장소에 적용하기

이 저장소 루트에서 Python 3.10 이상, Git, Node.js로 실행한다. GitHub까지 설정할 때는 로그인된 GitHub CLI가 필요하다. [team_init.py](team_init.py)는 독립 실행 명령이며 [`$team-init`](.agents/skills/team-init/SKILL.md)은 같은 명령을 AI가 호출하는 방법이다.

```sh
# 먼저 변경 계획 확인
python3 team_init.py ../library --repo octo/library --name "동아리 도서관"

# 새 공개 프로젝트 생성, 첫 커밋 게시, 협업 설정
python3 team_init.py ../library --repo octo/library --name "동아리 도서관" --create public --apply
```

- 경로와 `octo/library`를 실제 값으로 바꾼다. 새 원격은 로그인한 계정의 빈 대상에만 만든다. `--create private`는 비공개로 만든다. `--create`와 `--github`를 모두 빼면 로컬에만 설치한다.
- 기존 프로젝트는 먼저 로컬에 적용하고 PR로 병합한 뒤 `--github --apply`를 사용한다. 기본 브랜치가 다르면 `--branch develop`처럼 지정한다. 기존 문서와 스테이징은 보존하고 AGENTS.md에는 작업 안내를 추가한다.
- 공개 프로젝트의 GitHub 설정은 **Pages와 Wiki**를 함께 켠다. 공개를 생략하려면 `--no-publish`를 추가한다. 이 옵션은 이미 동작 중인 배포에는 영향을 주지 않는다. 원격 저장소 생성과 Projects 작성에는 각각 해당 GitHub 권한이 필요하다. [설정과 복구 절차](.agents/skills/team-init/references/github.md)
- 설치된 프로젝트는 별도 복사본으로 동작하며 기존 도구의 예제나 자체 지식은 포함하지 않는다.

### 사람이 읽는 Wiki와 지식 그래프

[GitHub Wiki](https://github.com/cryscham123/my_llm_wiki/wiki)에서 읽고 싶은 문서를 고른다. Home에는 문서별 안내와 결정 이력, 아직 문서에 포함되지 않은 지식이 나온다. 문서는 유형별로 정해진 항목과 순서에 따라 요약표, 상세 설명, 항목별 근거 순으로 구성한다. 미결 사항과 아직 측정하지 않은 결과는 표에서 명시한다.

팀원 AI가 [일곱 가지 양식](.agents/skills/team-knowledge/templates)을 참고해 [설명 문서](projects/team-wiki/wiki-pages)를 작성한다. 추가 프로젝트에서는 저장소 루트의 `wiki-pages/`를 쓴다. 근거가 있는 주제부터 만들고, 같은 유형을 여러 문서로 나눌 수 있다. [작성 방법](.agents/skills/team-knowledge/SKILL.md#사람이-읽는-wiki-문서)

| 문서 유형 | 독자가 하려는 일 |
| --- | --- |
| 프로젝트 개요 | 문제와 범위 파악 |
| [보유 자원](.agents/skills/team-knowledge/templates/Resources.md) | 장비 사양·수량, 소프트웨어 버전·라이선스, 신청 방법과 사용 제약 확인 |
| 요구사항 정의서 | 기대하는 동작과 인수 기준 확인 |
| 도메인 지식 | 공통 용어와 가정 이해 |
| 설계서 | 구성 요소의 역할, 처리 순서와 남은 쟁점 확인 |
| 기술 조사 및 실험 보고서 | 대안 비교, 실험 조건과 결과 해석 |
| 사용 및 개발 가이드 | 작업 재현과 성공 여부 확인 |

Actions가 PR에서 문서 형식과 근거 ID를 검사한다. 참조한 지식이나 출처가 바뀌면 재검토할 문서를 경고로 표시한다. 서술과 도표는 팀원 AI가 검토하고, 병합 후에는 별도 모델 호출 없이 목차, 인용한 설명, 상태, 근거 링크를 갱신한다.

```sh
python3 -B -m engine.wiki_home --repo cryscham123/my_llm_wiki --check
```

로그인한 GitHub CLI로 미리 볼 때는 `--check` 대신 `--home "$TEMP_DIR/Home.md"`를 사용한다. TEMP_DIR은 미리 만든 빈 임시 폴더다. 생성 파일은 Home과 `Team-*.md`다.

첫 문서가 없다면 GitHub에서 Home을 한 번 저장한다. 직접 쓴 문장은 `<!-- team-wiki:start -->`와 `<!-- team-wiki:end -->` 사이를 피해서 작성한다. 그 밖의 문장과 다른 페이지는 보존한다. 원본 문서를 제거하면 기존 자동 문서에 보관 안내를 남긴다. 두 표시가 잘못 짝지어지면 갱신을 멈춘다.

Pages의 그래프에는 지식과 출처 본문이 포함된다. 공개 범위를 먼저 확인한다. 새 프로젝트의 배포 변수는 `TEAM_WIKI_PAGES`와 `TEAM_WIKI_SYNC`다. 기존 Pages 주소와 도메인은 변경하지 않는다.

## 팀원 AI로 시작하기

팀 저장소를 열고 GitHub에 연결한 AI에게 **“어제 하던 메일 발송 작업 이어서 해줘”**처럼 평소대로 요청한다. [AGENTS.md](AGENTS.md)를 따르는 AI는 상황에 맞춰 아래 절차를 선택한다. 스킬을 직접 부르고 싶을 때는 표의 이름을 사용한다.

- **시작할 때** 내 검토 요청과 업무에 영향을 주는 제안을 먼저 확인한다.
- **작업 중** 오류를 해결하면 재현 조건, 조치와 검증 결과가 다른 작업에도 쓸모 있는지 살핀다. 이미 같은 기록이 있으면 그 근거를 재사용한다. 다른 팀원의 업무와 겹치면 충돌하는 부분만 보류하고 분담안을 준비한다.
- **마칠 때** 최신 기준과 완료 증거를 대조한다. “오늘은 여기까지”라고 하면 미완료 상태를 유지하고 이어서 확인할 항목을 정리한다.

개인 저장과 팀 게시 범위를 따로 위임할 수 있다. 예를 들어 **“이 프로젝트의 검증된 해결법은 개인 기록에 남겨. 팀에 올릴 때는 먼저 보여줘.”**라고 해두면 허용된 범위에서만 저장한다. 다음 세션에도 적용하려면 사용하는 AI의 개인 지침에 범위를 남긴다. 이 저장소에는 개인별 설정을 보관하지 않는다.

| 요청 예시 | 팀 AI가 읽는 절차 |
| --- | --- |
| “내 검토 요청과 내 제안에 달린 답변부터 봐줘.” | [`$team-pull`](.agents/skills/team-pull/SKILL.md) |
| “이 실험에서 확인한 사실만 공유 제안으로 만들어 줘.” | [`$team-knowledge`](.agents/skills/team-knowledge/SKILL.md) |
| “이 PR의 근거·반례·중복과 업무 영향을 검토해 줘.” | [`$team-lint`](.agents/skills/team-lint/SKILL.md) |
| “내 업무의 시작 이후 기준이 바뀌었는지 확인해 줘.” | [`$team-task`](.agents/skills/team-task/SKILL.md) |

가령 A가 PR에서 B를 검토자로 지정하면, B가 다음에 자신의 AI로 팀 업무를 시작할 때 요청을 읽는다. B가 리뷰를 남기면 A의 AI가 다음 작업 때 원래 PR에서 회신을 확인한다. 접속 사이에 AI를 실행하는 서버나 별도의 메시지 저장소는 없다.

GitHub MCP로 조회하거나 로그인한 GitHub CLI로 아래 명령을 실행한다. 기본 목록에는 계정, main SHA, 열린 PR·목표와 Issue별 Milestone 연결이 나온다. AI가 필요한 댓글·리뷰와 Projects 상태를 이어서 읽는다. 다른 팀에서는 저장소와 보드 번호를 해당 팀에 맞춘다.

```sh
sh .agents/skills/team-pull/scripts/pull.sh cryscham123/my_llm_wiki
```

목록 조회는 읽기 전용이다. 리뷰 게시·승인·업무 변경은 사용자가 허용한 범위와 GitHub 권한을 따르며, 권한이 부족하면 미조회 항목과 초안을 제시한다. 개인 AI의 검토와 팀의 승인을 구분해 원래 PR에 남긴다.

## 그래프에서 확인하기

1. **공유 지식 시스템**에서 ‘지식 그래프’를 선택한다. 상세 패널에서 **그래프 뷰어 → 지식 그래프**를 누르면 그래프 뷰어로 이동한다. 어디서 보든 화살표는 원래 관계의 방향을 유지하고, 밝은 이름은 이동할 노드를 가리킨다.
2. 상단에서 **스마트팩토리 · 예제**를 선택하고 ‘최소 지지율’을 검색한다. **변경 영향**을 누르면 지지 판정 기준과 후속 업무가 강조된다. 팔레트 부피만 계산하는 업무는 제외된다. 예제의 PR과 Issue는 전파를 시험하기 위한 가상 데이터다.
3. 드래그로 회전하고 휠로 확대한다. Shift를 누른 채 드래그하면 이동한다. 상단의 2D·3D 전환, 유형별 필터와 하단의 자동 회전·화면 맞춤을 사용할 수 있다. 모바일에서는 노드를 탭하고 두 손가락으로 확대한다.

## 직접 실행하기

Python 3.10 이상에서 추가 패키지 없이 실행한다.

```bash
python3 viewer/build.py --examples
python3 engine/wiki.py lint
python3 engine/wiki.py impact K-201.storage
python3 engine/wiki.py impact --factory K-102.minSupportRatio
python3 -B -m unittest discover -s tests -v
```

생성된 `dist/index.html`을 브라우저로 열면 된다. HTML에 선택한 프로젝트의 출처 본문과 지식이 들어간다. 공개 전에 공유 범위를 확인한다. `--examples`를 생략하면 선택한 프로젝트 하나만 포함한다. [Actions](https://github.com/cryscham123/my_llm_wiki/actions)에서 `knowledge-graph-3d` 파일을 내려받을 수도 있다.

| 경로 | 역할 |
| --- | --- |
| [engine/](engine/) | 지식 검증, GitHub 연결, 영향 추적, 개인 기록 |
| [viewer/](viewer/) | 네트워크 연결 없이 동작하는 3D·2D 뷰어와 생성기 |
| [projects/team-wiki/](projects/team-wiki/) | 시스템 자체를 설명하는 기본 프로젝트 |
| [templates/project/](templates/project/) | 다른 프로젝트에서 복사해 쓰는 빈 구조 |
| [tests/fixtures/](tests/fixtures/) | 실습 사례와 모의 업무 |

### 다른 프로젝트 연결

새 프로젝트에 `templates/project/`의 내용을 복사하고 자체 도메인 규칙과 공유 가능한 자료를 채운다. `labels.json`을 추가하면 유형·속성·관계와 ID에 읽기 쉬운 표시 이름을 지정할 수 있다.

```bash
python3 engine/wiki.py lint --project ../my-project
python3 viewer/build.py --project ../my-project --name "우리 팀" --output dist/team.html
```

`--github 소유자/저장소`를 추가하면 로그인된 GitHub CLI로 열린 업무, 같은 저장소의 선행 업무와 main에 병합된 결정을 포함한다. 대안으로 `--issues`와 `--pulls`에 [예약 예제](tests/fixtures/booking/) 형식의 JSON 배열 파일을 지정할 수 있다. 두 방식 모두 생성 시점의 스냅샷을 만든다. 공개용 기본 빌드는 개인 메모와 GitHub 실시간 데이터를 읽지 않는다.

### 배포

GitHub Pages의 게시 원본은 **GitHub Actions**다. [Wiki checks](.github/workflows/wiki.yml)가 main에 반영된 변경을 검사하고, 성공하면 생성한 `index.html` 한 파일만 게시한다. PR에서는 미리보기 파일만 생성한다.

공개 빌드에는 `projects/team-wiki/`와 두 예제가 들어간다. 이 경로의 자료는 출처 본문도 함께 공개된다. 개인 기록과 GitHub 실시간 업무는 읽지 않는다. 브라우저에 보이는 내용은 마지막 성공 빌드의 스냅샷이다.

- **재배포** — Actions → Wiki checks → Run workflow에서 main을 선택한다.
- **화면의 이름** — Settings → Secrets and variables → Actions → Variables에 `GRAPH_PROJECT_NAME`을 지정한 뒤 재배포한다. 변수가 비어 있으면 기본 이름 ‘공유 지식 시스템’을 사용한다.
- **사이트 주소** — 저장소 Settings → Pages에서 소유한 도메인을 연결할 수 있다. [GitHub 도메인 설정 안내](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)

## 어디에 한 번만 기록하나

| 항목 | 기준이 되는 위치 |
| --- | --- |
| 논의와 아이디어 | GitHub Discussions |
| 채택한 결정과 이유 | main에 병합한 PR의 결정 근거와 리뷰 이력 |
| 목표와 기한 | Milestone 제목과 Due date |
| 배경·성공 기준·공통 근거·달성 결과 | Milestone 설명 |
| AI가 제안한 업무 | Projects의 AI Suggest 열에 있는 초안 |
| 업무 범위·완료 조건·결과·담당자 | Issue 본문과 Assignees |
| 선행 업무 | Issue의 Relationships → Blocked by |
| 팀의 진행 단계 | Projects의 Status. Issue의 open/closed는 검토 대상 선별에 사용 |
| 원문 위치와 출처 평가 | [sources/](projects/team-wiki/sources/)의 근거 자료 |
| 도메인 지식 | [knowledge/](projects/team-wiki/knowledge/)의 JSON 객체 |
| 도메인 유형·단위·관계 규칙 | [ontology.json](projects/team-wiki/ontology.json) |
| 개인 조사와 제안 초안 | 팀 저장소 밖의 개인 디렉터리 |

GitHub가 제공하는 관계는 필요할 때 조회한다. 그래프와 인용 횟수는 매번 계산한다. 운영 데이터에 이슈 상태나 승인자 사본을 저장하지 않는다.

### 목표에서 업무까지

[목표 양식과 처리 절차](.agents/skills/team-task/SKILL.md#목표-정하기)에 따라 목표를 정하면 팀원 AI가 필요한 일을 기존 업무와 대조한다. AI Suggest에 초안을 놓고 팀에서 채택한 항목을 Issue로 전환한 뒤 목표를 선택한다. 한 업무의 완료 조건은 한 가지 결과에 집중한다.

| AI Suggest | Backlog | Ready | In Progress | Blocked | Done |
| --- | --- | --- | --- | --- | --- |
| AI가 제안한 초안 | 팀에서 채택 | 착수 조건 충족 | 진행 중 | 진행을 막는 사유 발생 | 결과 검증 완료 |

모든 업무가 끝나면 목표의 성공 기준을 직접 확인한다. 예를 들어 응답 시간 단축이 목표라면 최적화 작업이 끝난 뒤 같은 조건에서 응답 시간을 다시 측정해 달성 여부를 판단한다.

`--github`로 불러온 Issue의 Milestone 번호 7은 그래프에서 `M-7`로 보인다. 목표 설명의 `## 근거`에 연결한 지식·출처·결정이 바뀌면 해당 목표의 열린 업무와 그 후속 업무를 검토한다. 목표 설명의 직접 편집은 팀원 AI가 재조회 시 확인한다. 공개 Pages는 실시간 GitHub 업무를 불러오지 않는다.

## 팀에서 쓰는 순서

1. 개인 AI가 기존 출처와 지식, 열린 업무를 검색한다. 가설이나 이견은 Discussions에 남긴다.
2. 새 출처에는 원문 위치와 신뢰 근거를 적는다. 도메인 지식은 [지식 그래프](projects/team-wiki/knowledge/K-201.json)처럼 적용 범위와 날짜, 속성, 근거와 한계를 적어 PR로 제안한다.
3. 하나의 PR에서 여러 결정을 내리면 각각 고유한 짧은 이름을 붙인다. 아래 가상 PR 18번의 첫 결정은 `PR-18/storage`로 참조한다. PR의 본문과 리뷰 기록에 이유를 남긴다.

```markdown
## 결정 근거
- storage | K-201.storage | 객체별 파일을 사용해 수정 범위를 좁힌다.
- viewer | K-206.output | 브라우저에서 바로 열 수 있는 HTML로 배포한다.
```

4. Issue를 Milestone에 연결하고 `## 근거`에는 업무에만 필요한 추가 ID를 적는다. 저장 방식만 필요하면 `K-201.storage`, 해당 결정 전체가 필요하면 `PR-18/storage`를 사용한다. `K-201`은 해당 객체 전체에 의존한다는 뜻이다.
5. PR 검사에서 영향 후보를 읽고 실제 충돌 여부를 판단한다. 보류가 필요하면 Projects에서 상태를 변경하고 Issue에 원인 PR을 남긴다. 다른 보류 사유가 남아 있는지도 확인한다.

## 도메인 모델

- [지식 그래프](projects/team-wiki/knowledge/K-201.json)는 [도메인 스키마](projects/team-wiki/knowledge/K-202.json)를 검증 기준으로 참조한다. 해당 관계는 K-201의 `validatedBy`에 한 번만 적는다.
- `ontology.json`은 이 프로젝트에서 쓰는 규칙 파일이다. 각 유형의 속성은 모두 필수다. 자료형은 integer, number, boolean, string, strings(중복 없는 문자열 배열)이며 숫자는 단위와 범위를 정할 수 있다. 새 관계에는 출발 유형, 도착 유형, 필수 여부가 필요하다.
- `evidence`는 출처 목록이다. `relations`는 관계명별 대상 ID 배열이다. 공통 관계로 도출(derived_from), 반박(contradicts), 대체(supersedes), 무효화(invalidates)를 지원한다. 새 기록이 기존 기록을 대체해도 기존 ID는 보존한다.
- `impact`는 변경 전 관계도 검토한다. 출처나 적용 범위 변경은 해당 객체의 모든 속성을 확인한다. 특정 속성값만 바뀌면 같은 객체의 다른 속성은 제외한다. 데이터 형식과 필수 관계를 검증해도 내용의 진실성은 별도 검토가 필요하다.
- `usage`는 인용과 도출 경로를 따라 결정과 업무를 한 번씩 집계한다. 반박·대체·무효화·선행 업무는 인용에 포함하지 않는다.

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
