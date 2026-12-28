# 버추얼 아이돌 커뮤니티 API 명세

## 공통 규칙

- 로그인 요청은 `Authorization: Bearer {token}` 헤더를 보낸다.
- 아이돌별 커뮤니티는 첫 화면에서 아이돌을 골라 들어간다. 다른 아이돌과 글·댓글·메모를 공유하지 않는다.
- 아이돌 프로필과 공개 일정 조회는 로그인 없이 할 수 있다. 팬 커뮤니티와 메모 기능은 로그인한 팬이 사용한다.
- 게시글은 팬이 작성한다. 게시글을 만들면 해당 아이돌 AI가 프로필의 성격과 말투에 맞춰 댓글을 작성한다. 팬은 본인이 쓴 게시글만 삭제할 수 있으며 댓글·대댓글도 함께 삭제한다. 사진 파일은 보관한다.
- 아이돌 AI 댓글은 게시글마다 최대 5개다. 게시글 작성 시 달리는 첫 댓글도 포함한다. 한도에 도달해도 팬 댓글은 저장하며 아이돌 답글은 `null`이다.
- 팬 한 명은 하루에 사진을 세 장까지 받는다. 한도를 다 쓴 경우 게시글·댓글은 저장하고 아이돌 댓글로 한도를 알리며 사진 도구는 부르지 않는다.
- 아이돌이 보낸 사진은 댓글의 `photo_url`로 반환한다. 사진이 없거나 하루 한도를 다 썼으면 `null`이다.
- 메모는 팬 ID와 아이돌 ID별로 저장하고, 그 팬과 아이돌의 요청에서만 불러온다.

## 아이돌·일정 조회 라우터

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드 |
|---|---|---|---|---|---|---|
| GET | `/idols` | 아이돌 목록 보기 | 누구나 | 없음 | `{"idols":[{"idol_id":4,"name":"서휘","image_url":"/profiles/my_idol.png"}]}` | 200 목록 반환 |
| GET | `/idols/{idol_id}` | 아이돌 한 명의 프로필과 사진 주소 보기 | 누구나 | 경로 `idol_id` 정수 | `{"idol_id":4,"name":"서휘","age":22,"personality":"자기 관리에 철저하고 자신감 있지만, 팬의 작은 말도 잘 기억하는 다정한 성격","speaking_style":"부드럽고 차분한 반말. 가끔 짧게 장난을 건넨다","world":"비주얼 센터","look":"흑발과 검은 눈동자, 흰 피부, 은색 피어싱, 모자 없는 검정 제복","likes":["팬"],"catchphrase":"우리 오래오래 함께하자.","image_url":"/profiles/my_idol.png"}` | 200 프로필 반환, 404 없는 아이돌 |
| GET | `/idols/{idol_id}/schedules?month=2027-01` | 아이돌 일정 목록 보기. `month`를 생략하면 전체 일정 | 누구나 | 경로 `idol_id` 정수, 선택 쿼리 `month`는 `YYYY-MM` | `{"schedules":[{"schedule_id":4,"title":"온라인 팬미팅","kind":"팬미팅","starts_at":"2027-01-09T19:00"}]}` | 200 일정 반환, 404 없는 아이돌, 422 형식이 틀린 달 |

## 인증 라우터

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드 |
|---|---|---|---|---|---|---|
| POST | `/auth/signup` | 팬 가입 | 누구나 | `{"username":"fan01","password":"secret123","nickname":"별빛"}` | `{"user_id":1,"nickname":"별빛","role":"fan"}` | 201 가입 완료, 409 이미 있는 아이디, 422 빈 값 |
| POST | `/auth/login` | 로그인하고 토큰 받기 | 누구나 | `{"username":"fan01","password":"secret123"}` | `{"access_token":"발급된 토큰","token_type":"bearer"}` | 200 로그인 완료, 401 아이디 또는 비밀번호가 틀림 |
| GET | `/auth/me` | 내 닉네임과 역할 보기 | 로그인한 회원 | Bearer 토큰 헤더 | `{"user_id":1,"nickname":"별빛","role":"fan"}` | 200 회원 정보 반환, 401 토큰이 없거나 틀리거나 만료됨 |

## 팬 커뮤니티 라우터

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드 |
|---|---|---|---|---|---|---|
| GET | `/idols/{idol_id}/posts` | 고른 아이돌 커뮤니티의 게시글 보기 | 로그인한 회원 | Bearer 토큰 헤더, 경로 `idol_id` 정수 | `{"posts":[{"post_id":1,"idol_id":4,"author_user_id":1,"author_nickname":"별빛","content":"오늘 무대 정말 멋졌어!","created_at":"2026-12-28T10:00:00","idol_comment":{"comment_id":2,"content":"와줘서 고마워. 오래 기억할게!","photo_url":null}}]}` | 200 게시글 반환(없으면 빈 목록), 401 인증 실패, 404 없는 아이돌 |
| POST | `/fan/idols/{idol_id}/posts` | 팬 게시글 작성 및 해당 아이돌 AI 댓글 생성 | 로그인한 팬 | Bearer 토큰 헤더, 경로 `idol_id` 정수, `{"content":"오늘 무대 정말 멋졌어!"}` | `{"post_id":1,"idol_id":4,"author_nickname":"별빛","content":"오늘 무대 정말 멋졌어!","idol_comment":{"comment_id":2,"content":"와줘서 고마워. 오래 기억할게!","photo_url":null},"idol_comment_count":1}` | 201 게시글과 아이돌 댓글 생성, 401 인증 실패, 404 없는 아이돌, 422 비었거나 공백만 있는 글 |
| DELETE | `/fan/posts/{post_id}` | 내가 쓴 게시글과 그 댓글·대댓글 삭제. 사진 파일은 보관 | 로그인한 팬 | Bearer 토큰 헤더, 경로 `post_id` 정수 | 성공하면 응답 본문 없음 | 204 삭제 완료, 401 인증 실패, 403 팬이 아님, 404 게시글이 없거나 다른 팬의 글 |
| GET | `/posts/{post_id}/comments` | 게시글의 아이돌 댓글과 팬 댓글·대댓글 보기 | 로그인한 회원 | Bearer 토큰 헤더, 경로 `post_id` 정수 | `{"comments":[{"comment_id":2,"author_type":"idol","author_name":"서휘","content":"와줘서 고마워. 오래 기억할게!","photo_url":null,"parent_comment_id":null},{"comment_id":3,"author_type":"fan","author_name":"별빛","content":"다음 무대도 기다릴게!","parent_comment_id":null},{"comment_id":4,"author_type":"fan","author_name":"달빛","content":"나도 같이 기다릴게!","parent_comment_id":3}]}` | 200 댓글 반환(없으면 빈 목록), 401 인증 실패, 404 없는 게시글 |
| POST | `/posts/{post_id}/comments` | 팬 댓글 또는 대댓글 작성. 한도 내라면 아이돌 AI가 해당 팬 댓글에 대댓글로 답하기 | 로그인한 팬 | Bearer 토큰 헤더, 경로 `post_id` 정수, `{"content":"나도 같이 기다릴게!","parent_comment_id":3}`. `parent_comment_id` 생략 또는 `null`이면 일반 댓글 | `{"comment":{"comment_id":4,"post_id":1,"author_type":"fan","author_name":"달빛","content":"나도 같이 기다릴게!","parent_comment_id":3},"idol_reply":{"comment_id":5,"author_type":"idol","author_name":"서휘","content":"두 사람 다 와주면 더 힘날 것 같아!","photo_url":null,"parent_comment_id":4},"idol_comment_count":2}`. 한도 도달 시 `idol_reply`는 `null` | 201 팬 댓글 작성, 401 인증 실패, 404 게시글 또는 부모 댓글 없음, 422 비었거나 공백만 있는 댓글 |
| GET | `/fan/idols/{idol_id}/memories` | 해당 아이돌이 나에 대해 기억한 메모 보기 | 로그인한 팬 | Bearer 토큰 헤더, 경로 `idol_id` 정수 | `{"memories":[{"memory_id":7,"content":"별빛 팬은 12월 28일 시험을 봤다","created_at":"2026-12-28T10:00:00"}]}` | 200 메모 반환(없으면 빈 목록), 401 인증 실패 |
| DELETE | `/fan/memories/{memory_id}` | 내 메모 지우기 | 로그인한 팬 | Bearer 토큰 헤더, 경로 `memory_id` 정수 | 성공하면 응답 본문 없음 | 204 삭제 완료, 401 인증 실패, 404 메모가 없거나 다른 팬의 메모 |

## 매니저 라우터

| 메서드 | 주소 | 하는 일 | 쓰는 사람 | 요청 | 응답 | 상태 코드 |
|---|---|---|---|---|---|---|
| POST | `/manager/schedules` | 일정 등록 | 매니저 | Bearer 토큰 헤더, `{"idol_id":4,"title":"서휘 라이브","kind":"라이브 방송","starts_at":"2027-01-30T20:00"}` | `{"schedule_id":9,"idol_id":4,"title":"서휘 라이브","kind":"라이브 방송","starts_at":"2027-01-30T20:00"}` | 201 등록 완료, 401 인증 실패, 403 매니저가 아님, 404 없는 아이돌, 409 같은 아이돌의 같은 시각 일정이 있음, 422 시각 형식이 틀림 |
