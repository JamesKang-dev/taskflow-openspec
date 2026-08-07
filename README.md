# TaskFlow MVP

소규모 팀(3~5인)이 칸반 보드와 팀 채팅을 한 화면에서 오가며 업무를 추적하는 MVP. 인증 → 팀 생성/합류 → 칸반 → 채팅까지 하나의 흐름으로 동작한다.

기획 배경과 스펙 도출 과정은 [`docs/`](docs/)의 프로그램 정의서·스토리보드와 [`openspec/`](openspec/)의 spec-driven 아티팩트(`openspec/specs/`, `openspec/changes/archive/`)를 참고.

## 기능

- **인증** — 이메일/비밀번호 회원가입·로그인, JWT(24h) 발급, bcrypt 해시, stateless 로그아웃
- **팀** — 팀 생성 시 초대코드 자동 발급, 초대코드로 합류, 멤버 목록(owner/member), 팀 떠나기
- **칸반** — TODO/DOING/DONE 3컬럼, 드래그로 상태 변경, 담당자 지정(nullable), 필터(전체/@me/미할당), 삭제 권한(creator 또는 owner)
- **채팅** — 팀 단위 메시지, 5초 폴링(`since=` 증분 조회), 1000자 제한, 본인 메시지만 삭제

범위 외로 명시한 것: 알림, 파일 첨부, 전문 검색, 세분화된 권한, 다국어, WebSocket 실시간(`openspec/specs/` 및 `docs/` 참고).

## 기술 스택

| 영역 | 선택 |
|---|---|
| Backend | FastAPI + SQLAlchemy |
| DB | 로컬 SQLite / 운영 Neon Postgres (`DATABASE_URL` 하나로 전환) |
| Frontend | Vanilla JS + Tailwind (CDN), 프레임워크 없음 |
| 인증 | JWT(HS256) + bcrypt |
| 배포 | Vercel (FE 정적 파일 + BE Serverless Function) |
| 테스트 | pytest + FastAPI TestClient |

## 디렉토리 구조

```
backend/         FastAPI 앱 (app/), pytest 테스트 (tests/), 로컬 DB 초기화 스크립트 (scripts/)
frontend/        프론트엔드 원본 (로컬 개발 시 별도 정적 서버로 띄우는 용도)
public/          Vercel 배포용 정적 자산 (frontend/의 배포 사본 — 배포 전 동기화 필요)
api/index.py     Vercel Serverless Function 진입점 (backend/app/main.py의 FastAPI app을 로드)
openspec/        spec-driven 기획 산출물 (specs, 완료된 change의 archive)
docs/            원본 기획 문서 (프로그램 정의서, 스토리보드)
publish/         초기 디자인 목업 HTML (참고용 원본, 실제 서비스 코드 아님)
vercel.json      Vercel 빌드/출력 설정
requirements.txt Vercel 함수용 Python 의존성 (backend/requirements.txt와 동일 계열)
```

> `frontend/`가 편집 원본이고 `public/`은 배포용 사본이다. 프론트엔드를 수정했다면 배포 전에 `public/`에도 반영해야 한다.

## 로컬 실행

### 백엔드

```bash
cd backend
python -m venv .venv
./.venv/Scripts/python -m pip install -r requirements.txt   # Windows
# source .venv/bin/activate && pip install -r requirements.txt  # macOS/Linux

cp .env.example .env   # 필요시 값 조정 (기본값은 로컬 SQLite)
python -m scripts.init_db                    # 로컬 SQLite 테이블 생성
python -m uvicorn app.main:app --reload --port 8010
```

- API: http://127.0.0.1:8010
- Swagger UI: http://127.0.0.1:8010/docs

### 프론트엔드

```bash
cd frontend
python -m http.server 5500
```

- http://127.0.0.1:5500/login.html 부터 진입
- `frontend/api.js`가 호스트를 자동 판별: `127.0.0.1:5500`/`localhost:5500`에서는 백엔드(`http://127.0.0.1:8010`)로 요청하고, 그 외(배포 환경)에서는 같은 오리진으로 상대경로 요청한다.

### 테스트

```bash
cd backend
python -m pytest
```

인증/팀/칸반/채팅 스펙 시나리오를 검증하는 37개 테스트. 테스트마다 임시 SQLite로 격리되어 실행된다.

## 환경변수 (`backend/.env.example` 참고)

| 변수 | 설명 | 기본값 |
|---|---|---|
| `DATABASE_URL` | DB 연결 문자열. `sqlite:///...` 또는 Neon `postgresql://...` | `sqlite:///./taskflow.db` |
| `JWT_SECRET` | JWT 서명 시크릿 | (운영에서는 반드시 변경) |
| `JWT_EXPIRE_HOURS` | JWT 만료 시간 | `24` |
| `CORS_ORIGINS` | 콤마 구분 허용 오리진 (로컬 분리 실행 시에만 필요) | `localhost:3000,127.0.0.1:5500,localhost:5500` |

## 배포 (Vercel + Neon)

1. Vercel 프로젝트를 이 리포지토리에 연결 (`vercel link`)
2. 프로덕션 환경변수 등록:
   ```bash
   vercel env add DATABASE_URL production   # Neon 연결 문자열 (Pooled)
   vercel env add JWT_SECRET production     # 강력한 랜덤 시크릿
   ```
3. `frontend/`를 수정했다면 `public/`에 동기화
4. `vercel --prod` 로 배포

배포 구조: 정적 프론트엔드는 `public/`에서 서빙되고, `/auth/*`·`/teams/*`·`/tasks/*`·`/messages/*`·`/health` 등 API 경로는 `api/index.py`(FastAPI ASGI 앱)로 자동 라우팅된다. **`vercel.json`에 커스텀 `rewrites`를 추가하지 말 것** — Vercel의 Python 백엔드 프레임워크 감지 방식상 커스텀 rewrite의 목적지 경로가 실제 요청 경로를 덮어써서 모든 API가 404/500 처리되는 문제가 있었다 (원인 분석은 커밋 이력 참고).

## API 개요 (18개)

| 그룹 | 엔드포인트 |
|---|---|
| Auth | `POST /auth/signup`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` |
| Team | `POST /teams`, `POST /teams/join`, `GET /teams/{id}`, `GET /teams/{id}/members`, `DELETE /teams/{id}/leave` |
| Kanban | `POST /teams/{id}/tasks`, `GET /teams/{id}/tasks`, `GET /tasks/{id}`, `PUT /tasks/{id}`, `PATCH /tasks/{id}/status`, `DELETE /tasks/{id}` |
| Chat | `POST /teams/{id}/messages`, `GET /teams/{id}/messages`, `DELETE /messages/{id}` |

전체 요청/응답 스키마는 `/docs`(Swagger UI) 또는 [`openspec/specs/`](openspec/specs/)의 스펙 문서를 참고. 모든 에러 응답은 `{ "error": { "code": "...", "message": "...", "meta"?: {...} } }` 형식을 따른다.
