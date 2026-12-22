---
name: team-init
description: my_llm_wiki 팀 협업 환경을 새 프로젝트에 구축하거나 기존 GitHub 저장소에 추가한다. 빈 온톨로지와 네 협업 스킬, Projects, Discussions 및 선택적 Pages 배포를 설정할 때 사용한다.
---

# 프로젝트 시작

초기화 도구는 이 스킬의 실제 경로에 있는 `scripts/`에서 실행한다. 심볼릭 링크는 실제 경로로 해석한다. 복사본에 원본 engine·viewer·templates가 없으면 체크아웃의 스킬을 사용한다. 아래 S는 스킬 디렉터리, TARGET은 대상 절대 경로, REPO는 팀 소유자/저장소, BRANCH는 기본 브랜치다. 예시 프로젝트나 원본 위키에 대상 정보를 쓰지 않는다.

## 대상 확인과 로컬 적용

1. 기존 프로젝트는 Git 루트, 작업 중인 변경, origin과 실제 기본 브랜치, 기존 AGENTS.md·GitHub 설정을 읽는다. 기존 PR·업무와 겹치지 않는 제안 브랜치를 사용한다. 새 프로젝트는 새 경로와 기본 브랜치 main을 쓴다. 저장소·소유자·공개 범위가 불명확하면 외부 작업 전에 필요한 항목만 확인한다. 로컬만 요청하면 원격을 만들지 않는다.
2. 같은 옵션으로 미리보기 후 적용한다. `--name`은 그래프 표시명이다. 충돌하면 기존 파일을 유지하고 경로를 합의한다. 재실행에는 첫 적용과 같은 옵션을 쓴다. 기존에 수정한 파일을 자동 교체하지 않는다.

```sh
python3 -B "$S/scripts/init.py" "$TARGET" --repo "$REPO" --branch "$BRANCH" --name "$NAME"
python3 -B "$S/scripts/init.py" "$TARGET" --repo "$REPO" --branch "$BRANCH" --name "$NAME" --apply
```

3. 대상 루트에서 `python3 -B engine/wiki.py lint`, `node --check viewer/graph.js`와 `python3 -B viewer/build.py --output "$TEMP_DIR/index.html"`을 실행한다. TEMP_DIR은 새 개인 임시 폴더다. 기존 테스트도 확인한다. 출력과 Git 변경을 대조하고 무시된 파일, 기존 사용자 파일, 민감한 자료를 점검한다. 기존 PR 양식이 유지된 경우 필요한 근거 항목만 양식에 통합한다.
4. GitHub 작업을 요청받았으면 [GitHub 적용](references/github.md)을 따른다. 저장소 생성·게시, 협업 설정, 그래프 공개, 팀원 초대의 권한을 각각 확인한다. 이미 허용된 범위는 다시 묻지 않는다.

## 인계와 기획

경로와 브랜치, 실제 연결된 보드·저장소·배포 주소, 검증 결과, 미처리 항목을 보고한다. 준비가 끝나면 대화에서 이미 나온 목표, 제약, 결정, 미결 질문을 정리한다. 아직 목표가 없다면 팀이 해결할 문제부터 묻는다. 추측이나 시연용 데이터를 채우지 않는다. 이후 대상의 AGENTS.md와 TEAM-WIKI.md를 따른다.
