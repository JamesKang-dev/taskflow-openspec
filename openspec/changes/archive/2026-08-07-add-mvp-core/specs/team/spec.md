## Purpose

사용자가 팀을 생성하거나 초대코드로 합류하여 하나의 팀에만 소속되게 하고, 팀 범위 밖 접근을 차단한다.

## ADDED Requirements

### Requirement: 팀 생성 및 초대코드 발급
시스템은 사용자가 팀을 생성하면 자동으로 owner로 지정하고, 형식이 `^[A-Z]{4}-[0-9]{4}$`인 고유 초대코드를 생성해야 한다. 생성자의 `users.team_id`는 즉시 갱신되어야 한다.

#### Scenario: 정상 팀 생성
- **WHEN** 팀 미소속 사용자가 1~30자 팀 이름으로 `POST /teams`를 호출한다
- **THEN** 시스템은 201과 함께 `id`, `name`, `invite_code`, `owner_id`를 반환하고 생성자의 `team_id`를 갱신한다

#### Scenario: 팀 이름 형식 오류
- **WHEN** 팀 이름이 비어 있거나 30자를 초과한 채로 팀 생성을 시도한다
- **THEN** 시스템은 400과 `VALIDATION_ERROR`를 반환한다

### Requirement: 초대코드로 팀 합류
시스템은 유효한 초대코드를 가진 미소속 사용자를 해당 팀의 member로 합류시켜야 한다. 이미 다른 팀에 소속된 사용자는 합류할 수 없다.

#### Scenario: 정상 합류
- **WHEN** 팀 미소속 사용자가 유효한 초대코드로 `POST /teams/join`을 호출한다
- **THEN** 시스템은 200과 함께 팀 정보를 반환하고 사용자의 `team_id`를 해당 팀으로 갱신한다

#### Scenario: 형식 오류
- **WHEN** 초대코드가 `대문자4-숫자4` 형식이 아닌 채로 합류를 시도한다
- **THEN** 시스템은 400과 `{ error: { code: 'VALIDATION_ERROR' } }`를 반환한다

#### Scenario: 존재하지 않는 코드
- **WHEN** 형식은 올바르지만 어떤 팀과도 일치하지 않는 초대코드로 합류를 시도한다
- **THEN** 시스템은 404와 `{ error: { code: 'NOT_FOUND' } }`를 반환한다

#### Scenario: 이미 다른 팀 소속
- **WHEN** 이미 `team_id`가 있는 사용자가 다른 초대코드로 합류를 시도한다
- **THEN** 시스템은 409와 `{ error: { code: 'ALREADY_IN_TEAM' } }`를 반환한다

### Requirement: 팀 멤버 목록 조회
시스템은 팀 멤버 목록을 owner와 member 구분과 함께 반환해야 한다. 역할 세분화나 추방 기능은 제공하지 않는다.

#### Scenario: 멤버 목록 조회
- **WHEN** 팀 소속 사용자가 `GET /teams/{id}/members`를 호출한다
- **THEN** 시스템은 200과 함께 각 멤버의 `email`, 역할(`owner`/`member`), 합류 시각을 반환한다

### Requirement: 팀 떠나기
시스템은 사용자가 본인 소속 팀을 떠날 수 있게 해야 한다.

#### Scenario: 팀 떠나기
- **WHEN** 팀 소속 사용자가 `DELETE /teams/{id}/leave`를 호출한다
- **THEN** 시스템은 200을 반환하고 사용자의 `team_id`를 NULL로 갱신한다

### Requirement: 팀 멤버십 기반 접근 제어
시스템은 `/teams/{id}/*` 하위 모든 라우트에서 요청자가 해당 팀의 멤버인지 검증해야 한다. 비멤버의 요청(조회 및 쓰기 모두)은 거부되어야 한다.

#### Scenario: 비멤버의 접근 시도
- **WHEN** 팀 A 소속 사용자가 팀 B의 `/teams/{B_id}/*` 엔드포인트를 호출한다
- **THEN** 시스템은 403과 `{ error: { code: 'FORBIDDEN', message: '이 팀의 멤버가 아닙니다' } }`를 반환한다

#### Scenario: 팀 미소속 사용자의 접근 시도
- **WHEN** `team_id`가 NULL인 사용자가 임의의 `/teams/{id}/*` 엔드포인트를 호출한다
- **THEN** 시스템은 403 `FORBIDDEN`을 반환한다
