## Purpose

팀 내에서 TODO/DOING/DONE 3단계로 태스크를 만들고 이동시키며, 담당자 지정과 삭제 권한을 명확히 관리한다.

## ADDED Requirements

### Requirement: 태스크 생성
시스템은 팀 소속 사용자가 팀 범위의 태스크를 생성할 수 있게 해야 한다. 태스크는 생성 시 `status=TODO`, `creator_id=요청자`로 시작하며 `assignee_id`는 선택값(nullable)이다.

#### Scenario: 정상 생성
- **WHEN** 팀 멤버가 1~100자 제목으로 `POST /teams/{id}/tasks`를 호출한다
- **THEN** 시스템은 201과 함께 새 태스크(`id`, `title`, `status=TODO`, `creator_id`, `assignee_id`, `created_at`)를 반환한다

#### Scenario: 담당자 없이 생성
- **WHEN** `assignee_id`를 지정하지 않고 태스크를 생성한다
- **THEN** 시스템은 `assignee_id=NULL`로 태스크를 생성하며 이는 "미할당"으로 표시된다

### Requirement: 태스크 조회 및 필터
시스템은 팀의 태스크 목록을 생성일 내림차순으로 반환해야 하며, 전체/내 태스크(@me)/미할당 필터를 지원해야 한다. "내 태스크"는 `assignee_id`가 현재 사용자와 일치하는 태스크로 정의하며 `creator_id` 기준이 아니다.

#### Scenario: 전체 조회
- **WHEN** 팀 멤버가 `GET /teams/{id}/tasks`를 호출한다
- **THEN** 시스템은 200과 함께 해당 팀의 태스크를 `created_at` 내림차순으로 반환한다

#### Scenario: 내 태스크 필터
- **WHEN** `GET /teams/{id}/tasks?filter=me`를 호출한다
- **THEN** 시스템은 `assignee_id = 현재 사용자 id`인 태스크만 반환한다

#### Scenario: 미할당 필터
- **WHEN** `GET /teams/{id}/tasks?filter=unassigned`를 호출한다
- **THEN** 시스템은 `assignee_id IS NULL`인 태스크만 반환한다

#### Scenario: 단일 태스크 조회
- **WHEN** 팀 멤버가 `GET /tasks/{id}`를 호출한다
- **THEN** 시스템은 200과 함께 해당 태스크의 상세 정보를 반환한다

### Requirement: 태스크 상태 변경
시스템은 태스크의 상태(TODO/DOING/DONE)를 제목 수정과 분리된 엔드포인트로 변경할 수 있게 해야 한다.

#### Scenario: 드래그로 상태 변경
- **WHEN** 팀 멤버가 `PATCH /tasks/{id}/status`에 유효한 상태값(`TODO`|`DOING`|`DONE`)을 전달한다
- **THEN** 시스템은 200과 함께 갱신된 태스크를 반환한다

### Requirement: 태스크 제목 및 담당자 수정
시스템은 태스크의 제목과 담당자를 `PUT /tasks/{id}`로 수정할 수 있게 해야 한다.

#### Scenario: 제목 수정
- **WHEN** 팀 멤버가 1~100자의 새 제목으로 `PUT /tasks/{id}`를 호출한다
- **THEN** 시스템은 200과 함께 갱신된 태스크를 반환한다

### Requirement: 태스크 삭제 권한
시스템은 태스크 생성자(creator) 또는 팀 owner만 태스크를 삭제할 수 있게 해야 한다. 그 외 사용자의 삭제 요청은 거부되어야 한다.

#### Scenario: creator의 삭제
- **WHEN** 태스크 생성자가 `DELETE /tasks/{id}`를 호출한다
- **THEN** 시스템은 200을 반환하고 태스크를 삭제한다

#### Scenario: owner의 삭제 (타인 카드 포함)
- **WHEN** 팀 owner가 본인이 만들지 않은 태스크에 대해 `DELETE /tasks/{id}`를 호출한다
- **THEN** 시스템은 200을 반환하고 태스크를 삭제한다

#### Scenario: 권한 없는 삭제 시도
- **WHEN** creator도 owner도 아닌 팀 멤버가 `DELETE /tasks/{id}`를 호출한다
- **THEN** 시스템은 403과 `{ error: { code: 'FORBIDDEN' } }`를 반환한다
