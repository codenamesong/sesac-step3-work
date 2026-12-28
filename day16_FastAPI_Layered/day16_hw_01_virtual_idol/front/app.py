from html import escape
import json

import streamlit as st

from api_client import APIError, request


st.set_page_config(page_title="아이돌 커뮤니티", page_icon="✦", layout="wide")
st.markdown(
    """
    <style>
    .stApp { background: #f8f8fa; color: #16181d; }
    .block-container { max-width: 1440px; padding-top: 3rem;
        padding-bottom: 6rem; }
    .header-space { height: 1.4rem; }
    .brand { font-size: 1.35rem; font-weight: 850; letter-spacing: -.04em; }
    .brand-mark { color: #fff; background: #17191f; border-radius: 9px;
                  padding: .18rem .55rem; margin-right: .5rem; }
    .eyebrow { color: #737984; font-size: .78rem; font-weight: 700;
               letter-spacing: .12em; text-transform: uppercase; }
    .hero-title { font-size: 2.6rem; font-weight: 850; letter-spacing: -.055em;
                  line-height: 1.15; margin: .45rem 0; }
    .muted { color: #777d88; font-size: .9rem; }
    .site-footer { max-width: 1120px; margin: 3rem auto 0;
        color: #9299a3; text-align: center; font-size: .76rem; }
    .st-key-auth_shell { max-width: 480px; margin: 3rem auto 0;
        padding: 2rem; background: #fff; border-radius: 20px;
        box-shadow: 0 14px 36px rgba(25, 31, 42, .06); }
    .auth-title { font-size: 1.65rem; font-weight: 800;
        margin-bottom: 1.1rem; }
    .st-key-auth_shell [data-testid="stForm"] { border: 0; padding: 0; }
    .st-key-idol_hero { background: linear-gradient(115deg, #11151c, #303844);
        border-radius: 22px; padding: 2.2rem 3rem 0; overflow: hidden; }
    .st-key-idol_hero .hero-kicker { color: #bcc5d1; font-size: .82rem;
        font-weight: 700; letter-spacing: .13em; text-transform: uppercase; }
    .st-key-idol_hero .hero-name { color: white; font-size: 3.3rem;
        font-weight: 850; letter-spacing: -.06em; line-height: 1.1; margin: .5rem 0; }
    .st-key-idol_hero .hero-subtitle { color: #d4d9e1; font-size: 1rem; }
    .st-key-idol_hero img { max-height: 310px; object-fit: contain; }
    .st-key-community_picker { max-width: 1120px; margin: 0 auto; }
    [class*="st-key-idol_choice_"] { background: #fff; border: 0;
        border-radius: 18px; box-shadow: 0 10px 28px rgba(25, 31, 42, .05);
        padding: 1rem; margin: .25rem 0; position: relative; cursor: pointer; }
    [class*="st-key-idol_choice_"]:hover { box-shadow: 0 14px 30px rgba(25, 31, 42, .11); }
    .idol-choice { display: flex; align-items: center; gap: .65rem; min-height: 68px; }
    .idol-choice img { width: 64px; height: 64px; object-fit: cover;
        object-position: center 20%; border-radius: 50%; background: #f1f2f5;
        border: 0; }
    .idol-choice-name { color: #181b22; font-size: 1.12rem; font-weight: 800; }
    .idol-choice-caption { color: #687281; font-size: .78rem; }
    [class*="st-key-idol_choice_"] .stElementContainer:has(.stButton) {
        position: static; height: 0; }
    [class*="st-key-idol_choice_"] [data-testid="stButton"] { height: 0; }
    .stApp [class*="st-key-idol_choice_"] .stButton button { border-radius: 18px;
        position: absolute;
        inset: 0; z-index: 2; width: 100%; height: 100%; opacity: 0; cursor: pointer; }
    .st-key-detail_shell, .st-key-post_detail { max-width: 840px; margin: 0 auto; }
    .st-key-fan_feed { max-width: 720px; margin: 1.3rem auto 0; }
    .st-key-post_composer { background: #fff; border: 0;
        border-radius: 20px; box-shadow: 0 10px 30px rgba(25, 31, 42, .045);
        padding: 1.3rem 1.5rem .8rem; margin-bottom: 2rem; }
    .composer-heading { display: flex; align-items: center; gap: .8rem; margin-bottom: .85rem; }
    .composer-heading strong { display: block; font-size: 1.05rem; color: #181b22; }
    .composer-heading small { display: block; color: #78808b; margin-top: .1rem; }
    .st-key-post_composer [data-testid="stForm"] { border: 0; padding: 0; }
    .st-key-post_composer textarea { background: #f7f8fa; border: 0;
        border-radius: 12px; font-size: .95rem; }
    .feed-title { font-size: 1.35rem; font-weight: 800; margin: .35rem 0 .9rem; }
    .feed-title span { color: #8b919d; font-size: .9rem; font-weight: 600;
        margin-left: .25rem; }
    .post-article, [class*="st-key-feed_post_"] { background: #fff;
        border: 0; border-radius: 20px;
        box-shadow: 0 12px 32px rgba(25, 31, 42, .055); }
    .post-article { padding: 1.8rem 2rem 1.3rem; margin: .7rem 0 1.8rem; }
    [class*="st-key-feed_post_"] { padding: 1.2rem 1.35rem; margin: .35rem 0; }
    .post-meta { display: flex; align-items: center; gap: .72rem; }
    .post-avatar { display: inline-flex; align-items: center; justify-content: center;
        flex: none; width: 42px; height: 42px; border-radius: 50%;
        background: #28313e; color: #fff; font-size: 1.05rem; font-weight: 750; }
    .post-author { font-weight: 750; color: #181b22; line-height: 1.3; }
    .post-time { color: #8b919d; font-size: .78rem; }
    .post-label { margin-left: auto; color: #8b919d; font-size: .72rem;
        font-weight: 750; letter-spacing: .08em; }
    .post-content { font-size: 1.35rem; line-height: 1.7; white-space: pre-wrap;
        overflow-wrap: anywhere; margin: 1.6rem 0 1.8rem; }
    .post-footer { padding-top: .9rem;
        color: #626b78; font-size: .88rem; font-weight: 650; }
    .feed-content { font-size: 1.05rem; line-height: 1.6; white-space: pre-wrap;
        overflow-wrap: anywhere; margin: 1rem 0; min-height: 3.1rem; }
    .feed-comment { background: #f6f7f9; border-radius: 14px;
        padding: .9rem; margin-top: .55rem; }
    .comment-heading { display: flex; align-items: center; gap: .55rem;
        color: #181b22; font-size: .9rem; }
    .comment-heading strong { font-weight: 800; }
    .comment-avatar { display: inline-flex; align-items: center; justify-content: center;
        flex: none; width: 34px; height: 34px; border-radius: 50%;
        background: #e9edf2; color: #465160; font-weight: 750; overflow: hidden; }
    .comment-avatar img { width: 100%; height: 100%; object-fit: cover;
        object-position: center 20%; }
    .idol-badge { color: #00a1b5; font-size: .65rem; font-weight: 850;
        letter-spacing: .04em; }
    .comment-body { margin: .45rem 0 .55rem 2.7rem; white-space: pre-wrap;
        overflow-wrap: anywhere; line-height: 1.55; font-size: .94rem; }
    .photo-indicator { display: inline-block; margin-left: 2.7rem;
        color: #697381; font-size: .78rem; font-weight: 650; }
    .st-key-manager_form { background: #fff; border: 0;
        border-radius: 20px; box-shadow: 0 10px 30px rgba(25, 31, 42, .045);
        padding: 1.25rem 1.4rem; }
    .manager-idol { display: flex; align-items: center; gap: .8rem;
        margin-bottom: 1rem; }
    .manager-idol img { width: 52px; height: 52px; border-radius: 50%;
        object-fit: cover; object-position: center 20%; }
    .manager-idol strong { display: block; font-size: 1.08rem; }
    .manager-idol small { display: block; color: #78808b; }
    .st-key-manager_form [data-testid="stForm"] { border: 0; padding: 0; }
    [class*="st-key-comment_"] { padding: .9rem 0; }
    [class*="st-key-manage_post_"] button { font-size: 1.4rem; }
    .stApp textarea, [role="dialog"] textarea {
        resize: none !important; max-height: 240px !important; }
    @media (max-width: 600px) {
        .st-key-app_header [data-testid="stHorizontalBlock"] {
            display: grid !important; grid-template-columns: 1fr auto;
            align-items: center; gap: .5rem; }
        .st-key-app_header [data-testid="stColumn"] {
            width: auto !important; min-width: 0 !important; }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-manage_post_"]) {
            flex-wrap: nowrap; }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-manage_post_"]) > [data-testid="stColumn"] {
            min-width: 0 !important; }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-manage_post_"]) > [data-testid="stColumn"]:last-child {
            flex: 0 0 auto !important; width: auto !important; }
        .post-article { padding: 1.2rem; }
        .post-label { display: none; }
        .st-key-post_composer { padding: 1rem; }
        .st-key-auth_shell { padding: 1.25rem; margin-top: 1rem; }
        .st-key-community_picker [data-testid="stHorizontalBlock"] {
            display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: .75rem; }
        .st-key-community_picker [data-testid="stColumn"] {
            width: auto !important; min-width: 0 !important; }
        [class*="st-key-idol_choice_"] { padding: .8rem; margin: 0; }
        .idol-choice { gap: .45rem; min-height: 58px; }
        .idol-choice img { width: 52px; height: 52px; }
        .idol-choice-name { font-size: 1rem; }
        .idol-choice-caption { font-size: .65rem; }
    }
    @media (max-width: 700px) {
        .st-key-manager_calendar { display: none; }
    }
    .feed-note { color: #5e6570; font-size: .88rem; }
    [class*="st-key-card_"] { background: #fff; border-radius: 16px; padding: 1rem;
        box-shadow: 0 10px 28px rgba(25, 31, 42, .045); }
    [class*="st-key-day_"] { background: #eff0f4; border-radius: 9px;
        padding: .55rem; min-height: 3.4rem; }
    /* 버튼: 테두리선 없이 면 색으로만 구분한다 */
    .stApp button[kind^="primary"], .stApp button[kind^="secondary"] {
        border: 0; border-radius: 999px; box-shadow: none;
        padding: .45rem 1.05rem; font-weight: 650;
        transition: background-color .15s, color .15s; }
    .stApp button[kind^="secondary"] { background: #eceef3; color: #333b49; }
    .stApp button[kind^="secondary"]:hover,
    .stApp button[kind^="secondary"]:active { background: #dfe2ea; color: #16181d; }
    .stApp button[kind^="primary"] { background: #181b22; color: #fff; }
    .stApp button[kind^="primary"]:hover,
    .stApp button[kind^="primary"]:active { background: #343a48; color: #fff; }
    .stApp button[kind^="primary"]:focus-visible,
    .stApp button[kind^="secondary"]:focus-visible {
        outline: 3px solid #7c8cff; outline-offset: 2px; }
    .stApp [class*="st-key-confirm_"] button { background: #e5484d; color: #fff; }
    .stApp [class*="st-key-confirm_"] button:hover { background: #cd2b31; color: #fff; }
    .stApp .st-key-idol_hero button[kind="secondary"] { background: #fff; color: #17191f; }
    .stApp .st-key-idol_hero button[kind="secondary"]:hover { background: #e4e7ee; }
    [role="dialog"] button[kind^="secondary"] { border: 0; border-radius: 999px;
        background: #eceef3; color: #333b49; font-weight: 650; }
    [role="dialog"] button[kind^="secondary"]:hover { background: #dfe2ea; }
    [role="dialog"] [class*="st-key-confirm_"] button {
        border: 0; border-radius: 999px; background: #e5484d; color: #fff; }
    [role="dialog"] [class*="st-key-confirm_"] button:hover {
        background: #cd2b31; color: #fff; }
    div[data-testid="stDialog"] { align-items: center !important; }
    .header-user { color: #596372; font-size: .88rem; font-weight: 650;
        white-space: nowrap; }
    </style>
    """,
    unsafe_allow_html=True,
)


# 새로고침하면 session_state 가 비므로 브라우저 쿠키에 둔 토큰으로 로그인을 이어 간다
TOKEN_COOKIE = "idol_token"

if "token" not in st.session_state:
    st.session_state.token = st.context.cookies.get(TOKEN_COOKIE)
if "user" not in st.session_state:
    st.session_state.user = None

def logout():
    st.session_state.clear()
    st.session_state.token = None
    st.session_state.user = None


auth_error = None
if st.session_state.token:
    try:
        st.session_state.user = request("GET", "/auth/me", token=st.session_state.token)
    except APIError as error:
        if error.status_code == 401:
            logout()
            st.toast("로그인이 만료되었어요. 다시 로그인해 주세요.")
        else:
            auth_error = error

# 로그인 중이면 쿠키를 남기고, 로그아웃이나 만료 뒤에는 지운다
cookie_value = st.session_state.token or ""
max_age = 24 * 60 * 60 if cookie_value else 0
st.html(
    f"<script>document.cookie = {json.dumps(f'{TOKEN_COOKIE}={cookie_value}; max-age={max_age}; path=/; SameSite=Strict')};</script>",
    unsafe_allow_javascript=True,
)

with st.container(key="app_header"):
    top_left, top_right = st.columns([3, 2], vertical_alignment="center")
    with top_left:
        st.markdown(
            '<div class="brand"><span class="brand-mark">✦</span> IDOL SPACE</div>',
            unsafe_allow_html=True,
        )
    with top_right:
        if st.session_state.token:
            with st.container(
                horizontal=True, horizontal_alignment="right", vertical_alignment="center"
            ):
                if st.session_state.user:
                    st.markdown(
                        f'<span class="header-user">{escape(st.session_state.user["nickname"])} 님</span>',
                        unsafe_allow_html=True,
                        width="content",
                    )
                st.button("로그아웃", key="logout", on_click=logout)

st.markdown('<div class="header-space"></div>', unsafe_allow_html=True)
if auth_error:
    st.error(str(auth_error))
    st.stop()
role = st.session_state.user["role"] if st.session_state.user else None
if role == "fan":
    page = st.navigation([st.Page("fan.py", title="팬 커뮤니티")], position="hidden")
elif role == "manager":
    page = st.navigation([st.Page("manager.py", title="일정 관리")], position="hidden")
else:
    page = st.navigation([st.Page("login.py", title="로그인")], position="hidden")
page.run()
st.markdown('<footer class="site-footer">© 2026 IDOL SPACE</footer>', unsafe_allow_html=True)
