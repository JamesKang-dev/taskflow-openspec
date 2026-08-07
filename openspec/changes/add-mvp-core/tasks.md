## 1. 프로젝트 셋업

- [ ] 1.1 백엔드 디렉토리 구조 생성 (FastAPI 앱, 라우터, 모델, 스키마 분리)
- [ ] 1.2 SQLAlchemy 설정 및 `DATABASE_URL` 환경변수 기반 로컬(SQLite)/운영(Neon Postgres) 전환 구성
- [ ] 1.3 `.gitignore`에 로컬 SQLite 파일(`*.db`) 및 `.env` 추가
- [ ] 1.4 CORS 허용 도메인 설정
- [ ] 1.5 공통 에러 응답 헬퍼(`{ error: { code, message, meta? } }`) 구현
- [ ] 1.6 FastAPI 기본 Swagger UI(`/docs`) 활성화 확인

## 2. 데이터 모델

- [ ] 2.1 `users` 테이블 모델 (email UNIQUE, password_hash, team_id FK nullable, created_at)
- [ ] 2.2 `teams` 테이블 모델 (name, invite_code UNIQUE, owner_id FK, created_at)
- [ ] 2.3 `tasks` 테이블 모델 (team_id FK, title, status, creator_id FK, assignee_id FK nullable, created_at)
- [ ] 2.4 `messages` 테이블 모델 (team_id FK, user_id FK, content, created_at)
- [ ] 2.5 인덱스 추가: `tasks(team_id, created_at)`, `messages(team_id, created_at)`, `teams(invite_code)`, `users.team_id`
- [ ] 2.6 로컬 SQLite 초기 마이그레이션/테이블 생성 스크립트 작성

## 3. 인증 (auth)

- [ ] 3.1 bcrypt 비밀번호 해시 유틸 구현
- [ ] 3.2 JWT 발급/검증 유틸 구현 (24h 만료, 갱신 없음)
- [ ] 3.3 인증 미들웨어/의존성(Depends) 구현 - 만료 시 401 TOKEN_EXPIRED
- [ ] 3.4 `POST /auth/signup` - 이메일 형식/비밀번호 8자 검증, 중복 시 409 EMAIL_TAKEN
- [ ] 3.5 `POST /auth/login` - 실패 시 401 INVALID_CREDENTIALS (원인 미노출)
- [ ] 3.6 `POST /auth/logout` - stateless 200 응답
- [ ] 3.7 `GET /auth/me` - 현재 사용자 정보 반환

## 4. 팀 (team)

- [ ] 4.1 초대코드 생성기 구현 (`^[A-Z]{4}-[0-9]{4}$`, 충돌 시 재생성)
- [ ] 4.2 팀 멤버십 검증 의존성 구현 (`/teams/{id}/*` 공통 403 FORBIDDEN 처리)
- [ ] 4.3 `POST /teams` - 생성 + owner 지정 + `users.team_id` 갱신
- [ ] 4.4 `POST /teams/join` - 형식(400)/미존재(404)/중복소속(409) 에러 처리
- [ ] 4.5 `GET /teams/{id}` - 팀 정보 조회
- [ ] 4.6 `GET /teams/{id}/members` - owner/member 구분 포함 목록
- [ ] 4.7 `DELETE /teams/{id}/leave` - `team_id` NULL로 갱신

## 5. 칸반 (kanban)

- [ ] 5.1 `POST /teams/{id}/tasks` - 생성 (title 1~100자, assignee_id nullable)
- [ ] 5.2 `GET /teams/{id}/tasks` - 전체/@me/미할당 필터 + created_at desc 정렬
- [ ] 5.3 `GET /tasks/{id}` - 단일 상세 조회
- [ ] 5.4 `PUT /tasks/{id}` - 제목/담당자 수정
- [ ] 5.5 `PATCH /tasks/{id}/status` - 상태 변경 (TODO/DOING/DONE)
- [ ] 5.6 `DELETE /tasks/{id}` - creator 또는 owner만 허용, 그 외 403 FORBIDDEN

## 6. 채팅 (chat)

- [ ] 6.1 `POST /teams/{id}/messages` - 1000자 제한 서버측 검증(400 TOO_LONG)
- [ ] 6.2 `GET /teams/{id}/messages?since=` - 증분 조회, 메시지 누락 0건 보장
- [ ] 6.3 `DELETE /messages/{id}` - 본인만 허용, 그 외 403 NOT_OWNER

## 7. 프론트엔드 - 공통

- [ ] 7.1 `publish/theme.js`를 실제 프론트엔드 정적 자산으로 이전, 팔레트/컴포넌트 클래스 유지
- [ ] 7.2 `publish/*.html` 4종에서 데모 전용 코드(`stateBar`, `STATES` 목데이터 전환) 제거하고 실제 API 연동으로 교체
- [ ] 7.3 JWT localStorage 저장/조회/삭제 유틸 + fetch 공통 래퍼(401 시 자동 `/login` redirect) 구현
- [ ] 7.4 반응형 브레이크포인트(<768px 햄버거+풀스크린, 768~1024px 헤더 통합, >1024px 사이드 패널) 적용

## 8. 프론트엔드 - 화면별

- [ ] 8.1 로그인/회원가입 화면 - 실시간 validation + 서버 에러 매핑
- [ ] 8.2 팀 선택 화면 - 팀 생성/초대코드 합류 폼 + 에러 상태(형식/미존재/중복소속)
- [ ] 8.3 팀 멤버 목록 화면/패널
- [ ] 8.4 칸반 화면 - 3컬럼, 인라인 생성, HTML5 드래그로 `PATCH .../status` 호출, 카드 상세/수정/삭제 모달
- [ ] 8.5 칸반 empty state (신규 팀/카드 삭제 후)
- [ ] 8.6 채팅 화면 - 5초 폴링(`setInterval` + `since=`), 1000자 카운터, 본인 메시지 삭제 UI
- [ ] 8.7 채팅 empty state 및 폴링 실패 재시도 UI

## 9. 배포

- [ ] 9.1 Vercel 프로젝트 연결 (FE 정적 파일 + BE Serverless Functions)
- [ ] 9.2 Vercel Storage(Neon) 프로비저닝 및 `DATABASE_URL` 환경변수 연동
- [ ] 9.3 로컬 → 운영 배포 스모크 테스트 (회원가입~채팅 전체 플로우 1회 수동 확인)

## 10. 테스트 (개발 완료 후)

- [ ] 10.1 pytest 및 테스트용 DB(임시 SQLite) 픽스처 구성
- [ ] 10.2 auth 스펙 시나리오 테스트 (가입/로그인/만료/로그아웃 성공·실패 케이스)
- [ ] 10.3 team 스펙 시나리오 테스트 (생성/합류/멤버조회/떠나기/비멤버 403 케이스)
- [ ] 10.4 kanban 스펙 시나리오 테스트 (CRUD/필터/상태변경/삭제권한 케이스)
- [ ] 10.5 chat 스펙 시나리오 테스트 (전송/1000자초과/폴링 증분/삭제권한 케이스)
- [ ] 10.6 전체 pytest 스위트 실행 및 결과(통과/실패 요약) 보고
