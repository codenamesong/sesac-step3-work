from html import escape
import re

import streamlit as st

from api_client import APIError, media_url, request, stream_events


token = st.session_state.token


def api(method, path, **kwargs):
    return request(method, path, token=token, **kwargs)


def comment_body(comment, names):
    body = escape(comment["content"])
    if comment["author_type"] == "idol" and names:
        # 긴 이름부터 찾아야 '@별'이 '@별빛'의 앞부분만 굵게 하지 않는다
        mentions = "|".join(re.escape(escape(f"@{name}")) for name in sorted(names, key=len, reverse=True))
        body = re.sub(mentions, lambda found: f"<strong>{found.group()}</strong>", body)
    return f'<div class="comment-body">{body}</div>'


def fan_names(post, comments):
    return {post["author_nickname"]} | {
        item["author_name"] for item in comments if item["author_type"] == "fan"
    }


def comment_header(comment, idol):
    is_idol = comment["author_type"] == "idol"
    avatar_class = " idol-avatar" if is_idol else ""
    badge = '<span class="idol-badge">ARTIST</span>' if is_idol else ""
    avatar = (
        f'<img src="{escape(media_url(idol["image_url"]), quote=True)}" alt="{escape(idol["name"], quote=True)}">'
        if is_idol else escape(comment["author_name"][:1])
    )
    return (
        '<div class="comment-heading">'
        f'<span class="comment-avatar{avatar_class}">{avatar}</span>'
        f'<strong>{escape(comment["author_name"])}</strong>'
        f'{badge}'
        '</div>'
    )


def show_comment(comment, post_id, depth, idol, names):
    is_idol = comment["author_type"] == "idol"
    if depth:
        _, area = st.columns([min(depth, 2), 12])
    else:
        area = st.container()
    with area:
        with st.container(key=f"comment_{comment['comment_id']}"):
            st.markdown(comment_header(comment, idol), unsafe_allow_html=True)
            st.markdown(comment_body(comment, names), unsafe_allow_html=True)
            if is_idol and comment.get("photo_url"):
                st.image(media_url(comment["photo_url"]), width=420)
            if st.session_state.get("reply_to") == comment["comment_id"]:
                st.caption("이 댓글에 답글 작성 중")
            if st.button("답글 달기", key=f"reply_{post_id}_{comment['comment_id']}"):
                st.session_state.reply_to = comment["comment_id"]
                st.rerun()


def dialog_buttons(key, path, after_delete=()):
    with st.container(horizontal=True, horizontal_alignment="right"):
        if st.button("취소", key=f"cancel_{key}"):
            st.rerun()
        if st.button("삭제", key=f"confirm_{key}", type="primary"):
            try:
                api("DELETE", path)
            except APIError as error:
                st.error(str(error))
            else:
                for name in after_delete:
                    st.session_state.pop(name, None)
                st.rerun()


@st.dialog("게시물을 삭제할까요?")
def delete_post_dialog(post_id):
    st.write("게시물과 댓글이 삭제되며 되돌릴 수 없어요. 사진 파일은 보관합니다.")
    dialog_buttons(f"post_{post_id}", f"/fan/posts/{post_id}", ("selected_post_id", "reply_to"))


@st.dialog("메모를 삭제할까요?")
def delete_memory_dialog(memory_id):
    st.write("삭제한 메모는 되돌릴 수 없어요.")
    dialog_buttons(f"memory_{memory_id}", f"/fan/memories/{memory_id}")


def post_actions(post):
    if post.get("author_user_id") != st.session_state.user["user_id"]:
        return
    post_id = post["post_id"]
    if st.button("⋯", key=f"manage_post_{post_id}", help="게시물 삭제"):
        delete_post_dialog(post_id)


def write_post(idol_id, idol, content):
    """게시글을 올리고 아이돌 댓글을 받는 대로 보여 준 뒤, 저장된 게시글을 돌려줍니다."""
    st.markdown(f'<div class="feed-content">{escape(content)}</div>', unsafe_allow_html=True)
    status = st.status(f"{idol['name']}이(가) 댓글을 쓰고 있어요")
    comment = st.empty()
    text = ""

    def failed(message):
        status.update(label="댓글을 받지 못했어요", state="error")
        comment.empty()
        st.error(message)

    def events():
        try:
            yield from stream_events(
                f"/fan/idols/{idol_id}/posts/stream", token=token, json={"content": content},
            )
        except APIError as error:
            yield "error", {"message": str(error)}

    for event, data in events():
        if event == "error":
            failed(data["message"])
            return None
        if event == "status":
            text = ""
            comment.empty()
            status.update(label=data["message"], expanded=data["tool"] == "send_photo")
            if data["tool"] == "send_photo":
                status.write("1분쯤 걸려요. 그동안 이 화면의 다른 버튼을 누르거나 새로 고치지 마세요.")
        elif event == "text":
            text += data["text"]
        elif event == "done":
            text = data["idol_comment"]["content"]
        if text:
            comment.markdown(
                f'<div class="feed-comment"><strong>{escape(idol["name"])}</strong><br>'
                f'{escape(text).replace(chr(10), "<br>")}</div>',
                unsafe_allow_html=True,
            )
        if event == "done":
            status.update(label="댓글이 도착했어요", state="complete")
            return data


try:
    idols = api("GET", "/idols")["idols"]
    selected_id = st.session_state.get("idol_id")
    if selected_id is None:
        with st.container(key="community_picker"):
            st.markdown('<div class="hero-title">아티스트</div>', unsafe_allow_html=True)
            for start in range(0, len(idols), 4):
                for column, idol in zip(st.columns(4, gap="medium"), idols[start:start + 4]):
                    with column, st.container(key=f"idol_choice_{idol['idol_id']}"):
                        st.markdown(
                            '<div class="idol-choice">'
                            f'<img src="{escape(media_url(idol["image_url"]), quote=True)}" alt="{escape(idol["name"], quote=True)}">'
                            '<span>'
                            f'<span class="idol-choice-name">{escape(idol["name"])}</span><br>'
                            '<span class="idol-choice-caption">스페이스 보기 →</span>'
                            '</span></div>',
                            unsafe_allow_html=True,
                        )
                        if st.button(f"{idol['name']} 스페이스 입장", key=f"idol_{idol['idol_id']}", width="stretch"):
                            st.session_state.idol_id = idol["idol_id"]
                            st.session_state.pop("selected_post_id", None)
                            st.session_state.pop("show_older_posts", None)
                            st.rerun()
            st.markdown('<footer class="site-footer">© 2026 IDOL SPACE</footer>', unsafe_allow_html=True)
        st.stop()

    idol = api("GET", f"/idols/{selected_id}")
    post_id = st.session_state.get("selected_post_id")
    if post_id is None:
        with st.container(key="idol_hero"):
            headline, portrait = st.columns([3, 1], vertical_alignment="center")
            with headline:
                st.markdown(
                    f'<div class="hero-name">{escape(idol["name"])}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'<div class="hero-subtitle">{escape(idol["world"])}</div>',
                    unsafe_allow_html=True,
                )
                if st.button("다른 아이돌 선택"):
                    st.session_state.pop("idol_id", None)
                    st.session_state.pop("selected_post_id", None)
                    st.session_state.pop("reply_to", None)
                    st.session_state.pop("show_older_posts", None)
                    st.rerun()
            with portrait:
                st.image(media_url(idol["image_url"]), width="stretch")
        community, schedules, memories = st.tabs(["팬 게시글", "일정", "내 메모"])
    else:
        with st.container(key="detail_shell"):
            st.markdown(
                f'<div class="hero-title">{escape(idol["name"])}의 스페이스</div>',
                unsafe_allow_html=True,
            )
            community, schedules, memories = st.tabs(["팬 게시글", "일정", "내 메모"])

    with community:
        if post_id is None:
            posts = api("GET", f"/idols/{selected_id}/posts")["posts"]
            with st.container(key="fan_feed"):
                with st.container(key="post_composer"):
                    st.markdown(
                        '<div class="composer-heading">'
                        f'<span class="post-avatar">{escape(st.session_state.user["nickname"][:1])}</span>'
                        '<span><strong>팬 글 남기기</strong></span>'
                        '</div>',
                        unsafe_allow_html=True,
                    )
                    with st.form("post_form", clear_on_submit=True, border=False):
                        content = st.text_area(
                            "게시글 내용", placeholder=f"{idol['name']}에게 하고 싶은 이야기를 남겨 주세요",
                            label_visibility="collapsed", height="content",
                        )
                        hint, action = st.columns([3, 1], vertical_alignment="center")
                        with hint:
                            st.caption("사진을 부탁하면 아이돌이 댓글에 첨부해요.")
                        with action:
                            submitted = st.form_submit_button("게시하기", type="primary", width="stretch")
                    if submitted:
                        if not content.strip():
                            st.warning("내용을 입력해 주세요.")
                        else:
                            created = write_post(selected_id, idol, content)
                            if created is not None:
                                st.session_state.selected_post_id = created["post_id"]
                                st.session_state.show_older_posts = False
                                st.rerun()
                st.markdown(
                    f'<div class="feed-title">팬 게시글 <span>{len(posts)}</span></div>',
                    unsafe_allow_html=True,
                )
                if not posts:
                    st.info("아직 게시글이 없어요. 첫 글을 남겨 주세요.")
                visible_posts = posts if st.session_state.get("show_older_posts") else posts[:1]
                for post in visible_posts:
                    with st.container(key=f"feed_post_{post['post_id']}"):
                        author, options = st.columns([8, 1], vertical_alignment="center")
                        with author:
                            st.markdown(
                                '<div class="post-meta">'
                                f'<span class="post-avatar">{escape(post["author_nickname"][:1])}</span>'
                                '<span>'
                                f'<span class="post-author">{escape(post["author_nickname"])}</span><br>'
                                f'<span class="post-time">{escape(post["created_at"][:16].replace("T", " "))}</span>'
                                '</span></div>',
                                unsafe_allow_html=True,
                            )
                        with options:
                            post_actions(post)
                        preview = post["content"][:180]
                        st.markdown(
                            f'<div class="feed-content">{escape(preview)}{"…" if len(post["content"]) > 180 else ""}</div>',
                            unsafe_allow_html=True,
                        )
                        comments = api("GET", f"/posts/{post['post_id']}/comments")["comments"]
                        if st.button(f"💬 댓글 {len(comments)}", key=f"post_{post['post_id']}"):
                            st.session_state.selected_post_id = post["post_id"]
                            st.rerun()
                        if comments:
                            comment = next((item for item in comments if item["author_type"] == "idol"), comments[0])
                            photo_indicator = '<span class="photo-indicator">📷 사진 포함</span>' if comment.get("photo_url") else ""
                            st.markdown(
                                '<div class="feed-comment">'
                                f'{comment_header(comment, idol)}'
                                f'{comment_body(comment, fan_names(post, comments))}'
                                f'{photo_indicator}'
                                '</div>',
                                unsafe_allow_html=True,
                            )
                if len(posts) > 1:
                    if st.session_state.get("show_older_posts"):
                        if st.button("이전 글 접기", key="collapse_posts"):
                            st.session_state.show_older_posts = False
                            st.rerun()
                    elif st.button(f"이전 글 {len(posts) - 1}개 더 보기", key="expand_posts"):
                        st.session_state.show_older_posts = True
                        st.rerun()
        else:
            posts = api("GET", f"/idols/{selected_id}/posts")["posts"]
            post = next((item for item in posts if item["post_id"] == post_id), None)
            if post is None:
                st.warning("게시글을 찾을 수 없습니다.")
                st.session_state.pop("selected_post_id", None)
                st.stop()
            with st.container(key="post_detail"):
                back, options = st.columns([8, 1], vertical_alignment="center")
                with back:
                    if st.button(f"‹  {idol['name']}의 스페이스", key="back_to_feed"):
                        st.session_state.pop("selected_post_id", None)
                        st.session_state.pop("reply_to", None)
                        st.rerun()
                with options:
                    post_actions(post)
                comments = api("GET", f"/posts/{post_id}/comments")["comments"]
                st.markdown(
                    '<article class="post-article">'
                    '<div class="post-meta">'
                    f'<span class="post-avatar">{escape(post["author_nickname"][:1])}</span>'
                    '<span>'
                    f'<span class="post-author">{escape(post["author_nickname"])}</span><br>'
                    f'<span class="post-time">{escape(post["created_at"][:16].replace("T", " "))}</span>'
                    '</span><span class="post-label">FAN POST</span></div>'
                    f'<div class="post-content">{escape(post["content"])}</div>'
                    f'<div class="post-footer">댓글 {len(comments)}개</div>'
                    '</article>',
                    unsafe_allow_html=True,
                )
                st.subheader(f"댓글 {len(comments)}개")
                if not comments:
                    st.info("아직 댓글이 없어요. 첫 댓글을 남겨 주세요.")
                reply_to = st.session_state.get("reply_to")
                target = next((item for item in comments if item["comment_id"] == reply_to), None)
                if reply_to is not None and target is None:
                    st.session_state.pop("reply_to", None)
                    reply_to = None

                def show_composer():
                    if reply_to is not None:
                        st.caption(f"↳ {target['author_name']}에게 답글")
                        if st.button("답글 취소", key=f"cancel_reply_{post_id}"):
                            st.session_state.pop("reply_to", None)
                            st.rerun()
                    with st.form(f"comment_form_{post_id}", clear_on_submit=True, border=False):
                        content = st.text_area(
                            "답글 작성" if reply_to is not None else "댓글 작성",
                            placeholder="댓글을 입력해 주세요", height="content",
                        )
                        submitted = st.form_submit_button(
                            "답글 등록" if reply_to is not None else "댓글 등록", type="primary"
                        )
                    if submitted:
                        if not content.strip():
                            st.warning("댓글을 입력해 주세요.")
                        else:
                            with st.spinner("댓글을 등록하고 아이돌 답글을 기다리고 있어요."):
                                api(
                                    "POST", f"/posts/{post_id}/comments",
                                    json={"content": content, "parent_comment_id": reply_to}, timeout=240,
                                )
                            st.session_state.pop("reply_to", None)
                            st.rerun()

                by_parent = {}
                for comment in comments:
                    by_parent.setdefault(comment.get("parent_comment_id"), []).append(comment)

                def show_thread(parent_id=None, depth=0):
                    for comment in by_parent.get(parent_id, []):
                        show_comment(comment, post_id, depth, idol, fan_names(post, comments))
                        if reply_to == comment["comment_id"]:
                            show_composer()
                        show_thread(comment["comment_id"], depth + 1)

                show_thread()
                if reply_to is None:
                    st.divider()
                    show_composer()

    with schedules:
        st.subheader(f"{idol['name']}의 일정")
        items = api("GET", f"/idols/{selected_id}/schedules")["schedules"]
        if not items:
            st.info("등록된 일정이 없어요.")
        for number, item in enumerate(items):
            with st.container(key=f"card_schedule_{number}"):
                st.caption(item["kind"])
                st.write(f"**{item['title']}** · {item['starts_at'].replace('T', ' ')}")

    with memories:
        st.subheader(f"{idol['name']}이 기억하는 나")
        items = api("GET", f"/fan/idols/{selected_id}/memories")["memories"]
        if not items:
            st.info("아직 메모가 없어요.")
        for item in items:
            with st.container(key=f"card_memory_{item['memory_id']}"):
                st.write(item["content"])
                st.caption(item["created_at"][:16].replace("T", " "))
                memory_id = item["memory_id"]
                if st.button("메모 지우기", key=f"memory_{memory_id}"):
                    delete_memory_dialog(memory_id)
except APIError as error:
    st.error(str(error))
