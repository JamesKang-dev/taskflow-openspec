## Context

TaskFlow MVP는 `docs/TaskFlow_프로그램정의.pdf`(v1)와 `docs/TaskFlow_스토리보드.pdf`(v2, 43슬라이드)에서 사전 정의된 내용을 그대로 구현 기준으로 삼는다. v2는 v1의 빈틈을 메운 10건의 결정(users.team_id 도입, PATCH 상태분리, assignee_id 도입, stateless logout, 권한 검증 강화, DELETE leave 추가/GET teams 제거, 정성 검증으로 NFR 전환, GET /messages/{id} 제거, created_at 추가 등)을 반영한 최종본이며, 이번 change는 그 결정을 전제로 한다. 프론트엔드 디자인 기준은 `publish/` 아래 4개 HTML(login/team/kanban/chat.html)과 `theme.js`이며, 문서보다 우선하는 최종 시각 규격이다. 실제 API 개수는 storyboard 최종본 기준 Auth 4 + Team 5 + Task 6 + Chat 3 = 18개이다(v1의 Team 4/Chat 4 구성에서 재배치됨).

## Goals / Non-Goals

**Goals:**
- ACME(Assumptions/Constraints/Metrics/Examples)에 명시된 값을 그대로 구현 상수로 사용해 AI/개발자의 임의 해석 여지를 없앤다
- 로컬(SQLite)과 운영(Neon Postgres)을 `DATABASE_URL` 하나로 전환 가능하게 한다
- `/docs`(Swagger UI)에서 18개 API를 문서화와 동시에 수동 테스트 가능하게 한다

**Non-Goals:**
- 실시간(WebSocket) 갱신, 알림, 파일 첨부, 전문 검색, 세분화된 권한, 다국어 — proposal의 Out of Scope와 동일
- 자동화된 성능 측정 도구 도입 (드래그 반응성·1분 파악 등은 정성 검증으로 대체, 결정 #7)

## Decisions

### 기술 스택 (v1 비기능 요구사항 그대로 확정)
- Backend: FastAPI + SQLAlchemy. 로컬은 `sqlite:///./taskflow.db`, 운영은 `DATABASE_URL` 환경변수로 주입되는 Neon Postgres
- Frontend: Vanilla JS(ES6+) + Tailwind(CDN), 프레임워크 미사용
- 배포: Vercel(FE 정적 파일 + BE Serverless Functions) + Vercel Storage(Neon)
- 대안 검토: Node.js/Express도 가능했으나 v1에서 "AI가 임의 선택 방지"를 목적으로 FastAPI로 고정. 재검토하지 않음

### 인증 (JWT + bcrypt)
- 비밀번호는 bcrypt로 해시, JWT는 24시간 만료·갱신 토큰 없음
- 로그아웃은 stateless(블랙리스트 미도입) — 근거: 단순성 우선 + Day 2 범위 외. 트레이드오프: 탈취된 토큰은 만료 전까지 유효

### 데이터 모델 (4테이블, storyboard 최종 ER)
```
users(id, email UNIQUE, password_hash, team_id FK->teams NULL, created_at)
teams(id, name, invite_code UNIQUE 'AAAA-9999', owner_id FK->users, created_at)
tasks(id, team_id FK->teams, title, status TODO|DOING|DONE,
      creator_id FK->users, assignee_id FK->users NULL, created_at)
messages(id, team_id FK->teams, user_id FK->users, content, created_at)
```
- 인덱스: `tasks(team_id, created_at)`, `messages(team_id, created_at)`, `teams(invite_code)` UNIQUE, `users.team_id`
- 1인 1팀 제약은 `users.team_id`로 구현(정규화된 멤버십 테이블 대신 단순 FK 선택 — MVP 규모(팀당 5명, 결정표 #1)에서 충분)

### API 표면 (18개, Auth4/Team5/Task6/Chat3)
- Auth: `POST /auth/signup`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`
- Team: `POST /teams`, `POST /teams/join`, `GET /teams/{id}`, `GET /teams/{id}/members`, `DELETE /teams/{id}/leave`
- Task: `GET /teams/{id}/tasks`, `POST /teams/{id}/tasks`, `GET /tasks/{id}`, `PUT /tasks/{id}`, `PATCH /tasks/{id}/status`, `DELETE /tasks/{id}`
- Chat: `GET /teams/{id}/messages?since=`, `POST /teams/{id}/messages`, `DELETE /messages/{id}`
- 상태 변경(PATCH)과 제목 수정(PUT)을 분리한 이유: REST 의미 구분 + 칸반 드래그가 다른 필드 수정과 충돌하지 않게 하기 위함(결정 #3)

### 에러 응답 표준
모든 4xx/5xx는 `{ error: { code: SCREAMING_SNAKE, message: 한국어, meta?: {...} } }` 형태로 통일한다. 이 프로젝트에서 쓰는 코드: `VALIDATION_ERROR`, `EMAIL_TAKEN`, `INVALID_CREDENTIALS`, `TOKEN_EXPIRED`, `FORBIDDEN`, `NOT_FOUND`, `ALREADY_IN_TEAM`, `TOO_LONG`, `NOT_OWNER`.

### API 문서화 및 테스트 전략
- FastAPI 기본 Swagger UI(`/docs`, OpenAPI 자동 생성)를 그대로 노출해 API 탐색·수동 호출 테스트 채널로 사용한다. 별도 API 문서 페이지를 만들지 않는다
- 구현 완료 후 pytest로 각 spec의 시나리오(정상/에러/권한 케이스)를 검증하는 테스트를 작성하고, 작성 직후 전체 스위트를 실행하여 통과 여부를 사용자에게 보고한다. 테스트는 로컬 SQLite(임시 파일 또는 인메모리)로 실행한다

### 프론트엔드 디자인 시스템 (theme.js 기준 고정)
- 상태색 3종(TODO blue #4CA0E5/#1565B0, DOING orange #EF8B22/#A65A00, DONE green #00A65A/#007A42)은 칸반 상태 표시 전용
- red(#E1232B/#C21620)·purple(#7C40A2/#6B3590)은 theme.js에 이미 정의되어 있으며 각각 에러/경고, owner 배지 등 "시스템 강조색"으로 사용한다(상태색과 별개 용도)
- 카드는 무채색 배경 + 좌측 6px 띠로 색을 좁게 사용, 라이트/다크는 배경·글자 토큰만 교체되는 동일 구조
- `publish/*.html` + `theme.js`를 신규 프론트엔드 구현의 마크업·클래스 시작점으로 삼는다(각 파일의 `stateBar`/`STATES` 데모 전환 코드는 실제 서비스 코드에서 제거하고, 서버 데이터 연동 로직으로 교체)

## Risks / Trade-offs

- [Risk] JWT 갱신 토큰 부재로 세션이 24시간마다 강제 종료됨 → [Mitigation] 범위 내 수용된 트레이드오프로 문서화, 사용자에게는 자동 `/login` redirect로 매끄럽게 처리
- [Risk] 5초 폴링 방식은 WebSocket 대비 실시간성이 떨어짐 → [Mitigation] MVP 범위로 명시적으로 수용, `since` 파라미터로 메시지 누락 0건을 보장해 데이터 정합성만 확보
- [Risk] `users.team_id` 단일 FK 구조는 향후 한 사용자가 여러 팀에 속하는 확장에 취약 → [Mitigation] 결정표 #1에서 1인 1팀을 의도적 가정으로 명시, 확장 시 별도 멤버십 테이블로 마이그레이션 필요
- [Risk] publish HTML의 데모 전용 코드(`stateBar`, 하드코딩된 목데이터)를 걷어내지 않고 남기면 실제 서비스에 데모 UI가 노출될 수 있음 → [Mitigation] tasks.md에 "데모 코드 제거" 항목을 명시적으로 포함

## Migration Plan

- 그린필드 프로젝트이므로 기존 데이터 마이그레이션은 없음
- 로컬 개발 → `uvicorn` + SQLite 파일(git 제외)
- 운영 배포 → GitHub `main` push 시 Vercel 자동 배포, `DATABASE_URL`을 Neon Pooled 연결 문자열로 설정
- 롤백: Vercel의 이전 배포로 즉시 되돌리기(Vercel 표준 기능), DB 스키마 변경이 없는 한 별도 DB 롤백 불필요
