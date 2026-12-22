# GitHub 적용

`gh api user --jq .login`으로 계정과 팀 저장소를 대조한다. 스크립트는 미리보기가 기본이다. 실행할 때만 `--apply`를 붙인다.

- `--create public` 또는 `--create private`는 새 빈 경로와 로그인한 사용자의 새 원격을 대상으로 한다. 초기 파일을 검사하고 첫 커밋을 게시한다. 조직의 기존 저장소에는 아래 절차를 쓴다.
- 기존 저장소에는 먼저 로컬 설치를 적용하고 PR로 변경을 병합한다. 이후 같은 인수에 `--github`를 추가한다. origin과 기본 브랜치가 일치하는지, 원격 팀 위키 워크플로가 있는지 확인한다. 적용 전 기존 사이트, 충돌할 배포 설정, 원본 자료의 공개 범위를 확인한다.
- 공개 저장소는 Pages에 그래프와 출처 본문을 게시하고 GitHub Wiki의 Home을 갱신한다. `--no-publish`는 두 게시 기능의 신규 설정을 생략하며 기존 배포를 중단하지 않는다. 비공개 저장소는 자동 공개하지 않는다.
- 기존 Pages 주소와 도메인은 보존한다. Wiki 첫 문서가 없으면 해당 저장소의 Wiki 탭에서 Home을 한 번 저장한다. 이후 기본 브랜치 검사에 통과하면 Wiki Home과 주제별 문서의 자동 영역만 바뀐다. 기존 문서는 직접 수정하지 않는다.
- GitHub Projects는 연결된 보드를 재사용한다. 새 보드는 생성과 동시에 저장소에 연결하고 Status 기준 칸반과 AI Suggest, Backlog, Ready, In Progress, Blocked, Done을 확인한다. 기존 전용 보드는 열 ID를 유지하고 표준 다섯 상태에 AI Suggest만 추가한다. 사용자 지정 보드는 그대로 둔다. 새 보드 생성에 project 쓰기 권한이 부족하면 승인받은 뒤에만 `gh auth refresh -h github.com -s project`를 사용한다. 설정 중단 시 연결된 보드와 기존 상태를 확인하고 중복 생성을 피한다.
- 일부 작업만 성공하면 기존 원격을 다시 만들지 않는다. 기본 브랜치에 설치가 끝났다면 `--github`로 설정을 재개한다. `gh run list -R "$REPO" --workflow team-wiki.yml`과 실제 Pages URL, Wiki Home을 대조한다. GitHub 권한이 부족한 항목을 보고한다.
