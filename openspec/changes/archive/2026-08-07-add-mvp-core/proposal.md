## Why

소규모 팀(3~5인)이 칸반과 실시간에 가까운 채팅을 한 화면에서 오가며 업무를 추적할 도구가 없다. TaskFlow MVP는 인증, 팀 구성, 칸반 태스크 관리, 팀 채팅, 배포까지 하나의 완결된 흐름으로 Day 2 안에 제공해 "무정의 던지기"나 "부분 정의"로 인한 AI 구현 불일치를 막는다. 스토리보드 v2에서 확정된 10건의 결정(1인 1팀, PATCH 상태 분리, assignee_id 도입 등)을 반영한 완전 정의 상태에서 개발을 시작한다.

## What Changes

- 이메일+비밀번호 회원가입/로그인, bcrypt 해시, JWT(24h, 갱신 없음) 발급 및 stateless 로그아웃 추가
- 팀 생성(자동 초대코드 발급) · 초대코드 합류 · 멤버 목록 · 팀 떠나기 추가. `users.team_id`로 1인 1팀 제약
- 칸반 태스크 CRUD: TODO/DOING/DONE 3컬럼, 생성/상태 변경(PATCH)/제목 수정(PUT)/삭제/담당자(assignee_id, nullable) 지정
- 팀 단위 채팅: 5초 폴링(`since=` 파라미터), 1000자 제한, 본인 메시지만 삭제 가능
- 로컬(SQLite) / 운영(Vercel + Neon Postgres) 환경 분리 배포, `DATABASE_URL`로 전환
- FastAPI 기본 Swagger UI(`/docs`)를 통한 API 탐색·수동 테스트 활성화
- 개발 완료 후 pytest 기반 검증 테스트 작성 및 실행
- 프론트엔드는 Vanilla JS + Tailwind, `publish/` 4종 HTML과 `theme.js`에 정의된 팔레트·컴포넌트 클래스를 디자인 기준으로 따름
- 알림, 파일 첨부, 전문 검색, 세분화된 권한, 다국어, WebSocket 실시간은 이번 범위에서 제외 (Out of Scope)

## Capabilities

### New Capabilities
- `auth`: 회원가입, 로그인, JWT 발급/검증, stateless 로그아웃, 현재 사용자 조회
- `team`: 팀 생성/초대코드 발급, 초대코드 합류, 멤버 목록 조회, 팀 떠나기, 팀 멤버십 기반 접근 제어(403)
- `kanban`: 팀별 태스크 생성/조회/상태 변경/제목 수정/삭제, 담당자 지정 및 필터(@me/미할당), 삭제 권한(creator 또는 owner)
- `chat`: 팀별 메시지 전송/폴링 조회/삭제(본인만), 1000자 제한 검증

### Modified Capabilities
(해당 없음 - 이 프로젝트의 첫 change이며 기존 specs가 없음)

## Impact

- **신규 코드**: FastAPI 백엔드(인증/팀/칸반/채팅 라우터, SQLAlchemy 모델 4종, JWT 미들웨어), Vanilla JS + Tailwind 프론트엔드 9개 화면(`publish/` HTML을 출발점으로 재구성)
- **DB**: `users`, `teams`, `tasks`, `messages` 4테이블 신규 생성 (로컬 SQLite, 운영 Neon Postgres)
- **API**: Auth 4 + Team 5 + Task 6 + Chat 3 = 총 18개 엔드포인트 신규 추가
- **배포**: Vercel(FE+BE 서버리스) + Vercel Storage(Neon) 신규 연동
- **문서화**: FastAPI Swagger UI(`/docs`) 자동 노출
- **테스트**: pytest 테스트 스위트 신규 추가
