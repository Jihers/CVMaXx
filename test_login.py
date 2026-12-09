
import streamlit as st
from database.auth import show_login, logout

if show_login():
    user = st.session_state.auth_user

    st.success(f"Welcome, {user['full_name']}!")

    st.write("Email:", user["email"])
    st.write("Role:", user["role"])

    if st.button("Logout"):
        logout()
