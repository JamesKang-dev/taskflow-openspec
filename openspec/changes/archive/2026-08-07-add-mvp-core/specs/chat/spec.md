## Purpose

팀원들이 팀 단위 채팅으로 짧은 의사결정을 주고받을 수 있게 하며, 폴링 기반으로도 메시지 누락 없이 동기화되게 한다.

## ADDED Requirements

### Requirement: 메시지 전송
시스템은 팀 소속 사용자가 1000자 이내의 메시지를 팀 채팅에 전송할 수 있게 해야 한다. 길이 제한은 클라이언트와 서버 양쪽에서 검증되어야 한다.

#### Scenario: 정상 전송
- **WHEN** 팀 멤버가 1000자 이내 내용으로 `POST /teams/{id}/messages`를 호출한다
- **THEN** 시스템은 201과 함께 생성된 메시지(`id`, `user_id`, `content`, `created_at`)를 반환한다

#### Scenario: 1000자 초과
- **WHEN** 1000자를 초과하는 내용으로 메시지 전송을 시도한다
- **THEN** 시스템은 400과 `{ error: { code: 'TOO_LONG', limit: 1000, actual: <입력 길이> } }`를 반환한다

### Requirement: 메시지 폴링 조회
시스템은 팀 채팅 메시지를 `since` 파라미터로 증분 조회할 수 있게 해야 하며, 한 번 성공적으로 저장된(201) 메시지는 이후 모든 조회에서 100% 노출되어야 한다(삭제된 메시지는 예외).

#### Scenario: 최초 조회
- **WHEN** `since` 없이 `GET /teams/{id}/messages`를 호출한다
- **THEN** 시스템은 200과 함께 해당 팀의 최근 메시지 목록을 시각순으로 반환한다

#### Scenario: 증분 조회
- **WHEN** 이전 조회의 마지막 메시지 시각을 `since` 파라미터로 `GET /teams/{id}/messages?since=<timestamp>`를 호출한다
- **THEN** 시스템은 해당 시각 이후에 생성된 메시지만 반환한다

### Requirement: 메시지 삭제 권한
시스템은 메시지 작성자 본인만 자신의 메시지를 삭제할 수 있게 해야 한다. 팀 owner라도 타인의 메시지는 삭제할 수 없다.

#### Scenario: 본인 메시지 삭제
- **WHEN** 메시지 작성자가 `DELETE /messages/{id}`를 호출한다
- **THEN** 시스템은 200을 반환하고 메시지를 삭제한다

#### Scenario: 타인 메시지 삭제 시도
- **WHEN** 작성자가 아닌 사용자(owner 포함)가 `DELETE /messages/{id}`를 호출한다
- **THEN** 시스템은 403과 `{ error: { code: 'NOT_OWNER', message: '본인 메시지만 삭제 가능' } }`를 반환한다
