# GitHub 적용

## 저장소

- `gh api user --jq .login`으로 계정과 소유자를 확인한다. 현재 셸의 GH_REPO에 의존하지 말고 원격 대상과 팀 원본을 대조한다. 다른 팀 계정이나 포크에 임의로 쓰지 않는다.
- 새 원격 생성이 허용됐으면 기존 동명 원격 유무를 확인한다. 새 로컬 저장소에서 `gh repo create "$REPO" --private --source "$TARGET" --remote origin`을 사용한다. 공개 저장소는 공개 요청이 있을 때만 `--public`을 사용한다. 생성한 원격의 기본 브랜치와 origin을 다시 확인한다. 기존 원격은 그대로 사용한다.
- 변경 목록에서 이번에 만든 경로만 선택해 스테이징한다. 기존 스테이징이 있으면 별도 작업본으로 분리한다. 새 빈 저장소는 검증한 첫 커밋을 기본 브랜치에 푸시한다. 기존 프로젝트에서는 제안 브랜치를 푸시하고 PR을 만든다. 검사 성공과 팀의 병합 권한을 확인한다. 자동 단계가 멈추면 이미 생성한 항목부터 조회한다.

## 협업

```sh
python3 -B "$S/scripts/setup_github.py" "$REPO" --collaboration
python3 -B "$S/scripts/setup_github.py" "$REPO" --collaboration --apply
```

연결된 보드는 유지한다. 새 보드에서만 Backlog → Ready → In Progress → Blocked → Done 옵션을 만든다. 생성 직후 연결이 실패하면 출력된 URL을 확인해 해당 보드에서만 재개한다. 기존 보드 연결 요청은 `gh project link "$NUMBER" --owner "$OWNER" --repo "$REPO"`를 사용한다. 보드가 여러 개라면 사용할 보드를 확인하고 팀 지침에 기록한다. 기존 상태 이름과 대응 관계를 확인한다. 접근할 수 없는 보드를 새로 만들어 대체하지 않는다.

Projects 생성과 연결에는 project 쓰기 권한이 필요하다. 부족하면 권한 추가를 요청하고 승인받은 경우에만 `gh auth refresh -h github.com -s project`를 사용한다. 계정 설정, 초대, 기존 보드 편집은 요청한 범위에 한정한다.

## 선택적 그래프 공개

기본 브랜치의 `.github/workflows/team-wiki.yml`과 실제 공개할 출처·지식 전체를 검토한다. 기존 Pages 사이트, 다른 Pages 배포 워크플로 또는 사이트용 브랜치가 있으면 먼저 용도와 충돌을 확인한다. 기존 사이트의 배포 방식이나 도메인을 임의로 바꾸지 않는다. 기본 Pages 주소는 GitHub가 정한다.

```sh
python3 -B "$S/scripts/setup_github.py" "$REPO" --pages
python3 -B "$S/scripts/setup_github.py" "$REPO" --pages --apply
```

신규 공개 사이트만 자동 설정한다. 이미 팀 위키 전용 사이트를 만들어 둔 경우에는 해당 용도와 권한 확인 후 `gh variable set TEAM_WIKI_PAGES -R "$REPO" --body true`와 `gh workflow run team-wiki.yml -R "$REPO" --ref "$BRANCH"`로 재개한다. 공개 권한을 확인할 수 없는 경우 로컬 뷰어만 생성한다. 비공개 저장소를 공개로 전환하지 않는다.

`gh run list -R "$REPO" --workflow team-wiki.yml`로 해당 SHA의 실행과 배포 결과를 확인한다. `gh api "repos/$REPO/pages" --jq .html_url`의 실제 URL과 게시된 내용을 검증한다. 커스텀 도메인은 별도 요청이 있을 때만 소유권과 DNS를 확인하고 설정한다.
