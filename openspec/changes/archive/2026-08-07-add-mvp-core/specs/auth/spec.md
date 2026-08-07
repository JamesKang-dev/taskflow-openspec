## Purpose

이메일/비밀번호 기반 회원가입과 로그인을 제공하고, JWT로 이후 모든 API 요청의 신원을 증명할 수 있게 한다.

## ADDED Requirements

### Requirement: 회원가입
시스템은 이메일과 비밀번호로 신규 계정을 즉시 생성해야 한다(이메일 인증 없음). 이메일은 `users.email`에 UNIQUE 제약을 가지며, 비밀번호는 bcrypt로 해시하여 저장해야 한다.

#### Scenario: 정상 가입
- **WHEN** 사용자가 올바른 형식의 이메일과 8자 이상 비밀번호로 `POST /auth/signup`을 호출한다
- **THEN** 시스템은 201과 함께 사용자 레코드를 생성하고 JWT를 반환한다

#### Scenario: 이메일 형식 오류
- **WHEN** 이메일이 유효한 형식이 아닌 채로 가입을 시도한다
- **THEN** 시스템은 400과 `{ error: { code: 'VALIDATION_ERROR', message } }`를 반환한다

#### Scenario: 비밀번호 길이 미달
- **WHEN** 비밀번호가 8자 미만인 채로 가입을 시도한다
- **THEN** 시스템은 400과 `VALIDATION_ERROR`를 반환한다

#### Scenario: 이메일 중복
- **WHEN** 이미 가입된 이메일로 가입을 시도한다
- **THEN** 시스템은 409와 `{ error: { code: 'EMAIL_TAKEN', message } }`를 반환한다

### Requirement: 로그인
시스템은 이메일과 비밀번호가 일치하면 24시간 유효한 JWT를 발급해야 한다. 자격 증명 실패 시 이메일 존재 여부를 노출하지 않는 단일 메시지로 응답해야 한다.

#### Scenario: 정상 로그인
- **WHEN** 등록된 이메일과 올바른 비밀번호로 `POST /auth/login`을 호출한다
- **THEN** 시스템은 200과 함께 24시간 만료(exp)의 JWT, 그리고 `team_id`를 포함한 사용자 정보를 반환한다

#### Scenario: 자격 증명 불일치
- **WHEN** 존재하지 않는 이메일이거나 비밀번호가 틀린 채로 로그인을 시도한다
- **THEN** 시스템은 401과 `{ error: { code: 'INVALID_CREDENTIALS', message: '이메일 또는 비밀번호가 일치하지 않습니다' } }`를 반환하며, 두 실패 원인을 구분하지 않는다

### Requirement: 세션 만료 및 stateless 로그아웃
JWT는 발급 후 24시간이 지나면 무효해야 하며, 갱신 토큰은 제공하지 않는다. 로그아웃은 서버에 토큰 블랙리스트를 두지 않고 클라이언트가 토큰을 폐기하는 방식으로 동작해야 한다.

#### Scenario: 만료된 토큰으로 요청
- **WHEN** 발급 후 24시간이 지난 JWT로 보호된 API를 호출한다
- **THEN** 시스템은 401과 `{ error: { code: 'TOKEN_EXPIRED', message } }`를 반환한다

#### Scenario: 로그아웃 호출
- **WHEN** 유효한 JWT로 `POST /auth/logout`을 호출한다
- **THEN** 시스템은 200 빈 응답을 반환하며 서버 측에서 토큰을 무효화하지 않는다

### Requirement: 현재 사용자 조회
시스템은 유효한 JWT로 현재 로그인한 사용자의 정보(`id`, `email`, `team_id`)를 조회할 수 있게 해야 한다.

#### Scenario: 내 정보 조회
- **WHEN** 유효한 JWT로 `GET /auth/me`를 호출한다
- **THEN** 시스템은 200과 함께 현재 사용자의 `id`, `email`, `team_id`를 반환한다
