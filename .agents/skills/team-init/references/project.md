## 목표와 업무

[Milestones](https://github.com/cryscham123/my_llm_wiki/milestones)에 목표와 기한을 등록하고 설명에 배경·성공 기준·근거·달성 결과를 적는다. [목표 양식](.agents/skills/team-task/SKILL.md#목표-정하기)을 사용한다. AI Suggest의 초안을 채택하면 같은 항목을 Issue로 전환하고 Milestone을 선택해 Backlog로 옮긴다. 목표 달성 여부는 성공 기준으로 검증한다.

## 초기 기획과 검증

처음에는 목표, 제약, 근거가 있는 결정과 미결 질문을 나눈다. 팀과 합의한 개념부터 `ontology.json`의 types에 추가하고 필요한 관계만 relations에 둔다. 출처는 `sources/S-001.md`처럼 제목과 원문, 출처 평가를 2단계 제목으로 구분한다. 지식은 `knowledge/K-001.json`처럼 id, type, asOf, scope, properties, evidence, confidence, relations를 기록한다. 예시 번호는 사용 가능한 번호로 바꾼다.

```sh
TEMP_DIR=$(mktemp -d)
python3 -B engine/wiki.py lint
python3 -B viewer/build.py --output "$TEMP_DIR/team-wiki-preview.html"
```

Python 3.10 이상을 사용한다. TEMP_DIR은 프로젝트 밖의 비어 있는 개인 임시 폴더로 지정한다. 표시 이름은 team-wiki-name.txt에 둔다. GitHub 조회는 `--github OWNER/REPO`를 추가한다. 오프라인에서는 `--issues`에 number, state, body, blocked_by(선행 번호 배열), 선택 항목 milestone(GitHub의 number, title, state, due_on, description)을 담은 배열, `--pulls`에 number, merged_at, base.ref, body를 담은 배열의 파일 경로를 준다. 결과는 공개 폴더 밖에 저장한다.

공개 저장소의 GitHub 설정을 적용하면 Pages에 출처 본문과 지식을 포함한 그래프를 게시한다. GitHub Wiki의 Home은 문서와 결정 이력을 안내한다. 팀원 AI가 [일곱 양식](.agents/skills/team-knowledge/templates)에서 골라 `wiki-pages/`에 설명을 엮는다. [작성과 검토 절차](.agents/skills/team-knowledge/SKILL.md#사람이-읽는-wiki-문서)에 따라 같은 PR에서 근거까지 확인한다. 첫 페이지가 없으면 Home을 한 번 저장한다. 자동 영역 밖의 수기 본문은 유지한다. 각각 TEAM_WIKI_PAGES, TEAM_WIKI_SYNC 저장소 변수로 갱신을 제어한다.

## 개인 기록

GitHub origin이 연결된 저장소 루트에서 `python3 -B engine/personal.py list`로 확인한다. 새 메모는 `save P-001`에 표준 입력으로, 공유 초안은 `prepare P-001 S-001`에 별도로 전달한다. `preview P-001 S-001`로 공유 문안을 확인한 뒤 위임된 범위에서 제안 브랜치에서 `export P-001 S-001 --reviewed 검토코드`로 내보낸다. 기존 파일은 보존한다.
