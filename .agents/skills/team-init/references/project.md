## 초기 기획과 검증

처음에는 목표, 제약, 근거가 있는 결정과 미결 질문을 나눈다. 팀과 합의한 개념부터 `ontology.json`의 types에 추가하고 필요한 관계만 relations에 둔다. 출처는 `sources/S-001.md`처럼 제목과 원문, 출처 평가를 2단계 제목으로 구분한다. 지식은 `knowledge/K-001.json`처럼 id, type, asOf, scope, properties, evidence, confidence, relations를 기록한다. 예시 번호는 사용 가능한 번호로 바꾼다.

```sh
TEMP_DIR=$(mktemp -d)
python3 -B engine/wiki.py lint
python3 -B viewer/build.py --output "$TEMP_DIR/team-wiki-preview.html"
```

Python 3.10 이상을 사용한다. TEMP_DIR은 프로젝트 밖의 비어 있는 개인 임시 폴더로 지정한다. 표시 이름은 team-wiki-name.txt에 둔다. GitHub 조회는 `--github OWNER/REPO`를 추가한다. 오프라인에서는 `--issues`에 number, state, body, blocked_by(선행 번호 배열)를 담은 배열, `--pulls`에 number, merged_at, base.ref, body를 담은 배열의 파일 경로를 준다. 결과는 공개 폴더 밖에 저장한다.

기본 브랜치 병합 후 자동 배포하려면 공개 범위를 확인하고 GitHub Pages 게시 원본을 GitHub Actions로 설정한 뒤 저장소 변수 TEAM_WIKI_PAGES를 true로 지정한다. Team wiki checks를 기본 브랜치에서 실행하고 배포 결과가 돌려준 실제 URL을 사용한다. 배포 HTML에는 이 프로젝트의 출처 본문과 지식이 들어간다.

## 개인 기록

GitHub origin이 연결된 저장소 루트에서 `python3 -B engine/personal.py list`로 확인한다. 새 메모는 `save P-001`에 표준 입력으로, 공유 초안은 `prepare P-001 S-001`에 별도로 전달한다. `preview P-001 S-001`로 공유 문안을 확인한 뒤 위임된 범위에서 제안 브랜치에서 `export P-001 S-001 --reviewed 검토코드`로 내보낸다. 기존 파일은 보존한다.
