import streamlit as st
from database.client import get_supabase


def show_login():
    """Display login page and authenticate users."""

    if "auth_user" in st.session_state:
        return True

    st.title("CVMaXx")
    st.subheader("Cervical Vertebral Maturation Assessment")
    st.write("Please log in to access the system.")

    with st.form("login_form"):
        email = st.text_input("Email Address")
        password = st.text_input(
            "Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Login",
            use_container_width=True
        )

    if submitted:
        if not email or not password:
            st.warning("Please enter your email and password.")
            return False

        try:
            supabase = get_supabase()

            # Authenticate user
            response = supabase.auth.sign_in_with_password({
                "email": email,
                "password": password
            })

            user = response.user

            if not user:
                st.error("Login failed. Please try again.")
                return False

            # Retrieve user profile and role
            profile = (
                supabase.table("users")
                .select("user_id, full_name, email, role")
                .eq("user_id", user.id)
                .single()
                .execute()
            )

            if not profile.data:
                supabase.auth.sign_out()
                st.error("User profile not found.")
                return False

            # Save authenticated user information
            st.session_state.auth_user = profile.data

            st.rerun()

        except Exception as e:
            st.error("Login unsuccessful.")
            st.exception(e)

            return False


def logout():
    """Log out the current user."""

    try:
        supabase = get_supabase()
        supabase.auth.sign_out()
    finally:
        st.session_state.pop("auth_user", None)
        st.session_state.pop("supabase_client", None)
        st.rerun()
