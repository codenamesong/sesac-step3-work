import streamlit as st

from api_client import APIError, request


with st.container(key="auth_shell"):
    st.markdown('<div class="auth-title">로그인</div>', unsafe_allow_html=True)
    login_tab, signup_tab = st.tabs(["로그인", "회원가입"])
    with login_tab:
        with st.form("login_form", border=False):
            username = st.text_input("아이디", key="login_username")
            password = st.text_input("비밀번호", type="password", key="login_password")
            submitted = st.form_submit_button("로그인", type="primary", width="stretch")
        if submitted:
            try:
                login = request("POST", "/auth/login", json={"username": username, "password": password})
                user = request("GET", "/auth/me", token=login["access_token"])
                st.session_state.token = login["access_token"]
                st.session_state.user = user
                st.rerun()
            except APIError as error:
                st.error(str(error))
    with signup_tab:
        with st.form("signup_form", border=False):
            new_username = st.text_input("새 아이디")
            new_nickname = st.text_input("닉네임")
            new_password = st.text_input("새 비밀번호", type="password")
            signed_up = st.form_submit_button("팬 가입하기", type="primary", width="stretch")
        if signed_up:
            try:
                request(
                    "POST", "/auth/signup",
                    json={"username": new_username, "nickname": new_nickname, "password": new_password},
                )
                login = request(
                    "POST", "/auth/login",
                    json={"username": new_username, "password": new_password},
                )
                st.session_state.token = login["access_token"]
                st.session_state.user = request("GET", "/auth/me", token=login["access_token"])
                st.rerun()
            except APIError as error:
                st.error(str(error))
