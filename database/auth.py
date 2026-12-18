
import streamlit as st
from database.client import get_supabase
import base64
from pathlib import Path

# Get the project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Local X-ray image path
XRAY_PATH = PROJECT_ROOT / "src" / "Purple Lateral X-Ray.png"

# Convert image to Base64
def get_xray_base64():
    with open(XRAY_PATH, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode()

def show_login():

    if "auth_user" in st.session_state:
        return True

    st.markdown("""
    <style>
    /* PAGE BACKGROUND */
    .stApp {
        background: #F3F6FC;
    }

    .block-container {
        max-width: 1200px;
        padding-top: 3rem;
        padding-bottom: 2rem;
    }

    /* REMOVE STREAMLIT FORM DEFAULT BORDER */
    div[data-testid="stForm"] {
        border: none;
        background: white;
        border-radius: 18px;
        padding: 28px 30px;
        box-shadow: 0 8px 35px rgba(45, 68, 120, 0.08);
        max-width: 420px;
        margin: auto;
    }

    /* LEFT MEDICAL PANEL */
    .medical-panel {
        background: linear-gradient(145deg, #E5ECFC, #EDEBFA);
        border-radius: 22px;
        min-height: 560px;
        padding: 35px;
        position: relative;
        overflow: hidden;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        border: 1px solid #E0E7F5;
    }

    .medical-label {
        display: inline-block;
        background: rgba(255,255,255,0.75);
        color: #596CA7;
        padding: 7px 13px;
        border-radius: 20px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 1px;
    }

    .medical-heading {
        color: #28375F;
        font-size: 32px;
        line-height: 1.3;
        font-weight: 750;
        margin-top: 25px;
    }

    .medical-description {
        color: #7280A0;
        font-size: 14px;
        line-height: 1.8;
        max-width: 390px;
    }

    .xray-container {
        position: relative;
        width: 100%;
        height: 260px;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-top: 15px;
        overflow: hidden;
        border-radius: 15px;
        background: rgba(255,255,255,0.45);
    }

    .xray-container img {
        width: 100%;
        height: 100%;
        object-fit: contain;
        opacity: 0.9;
    }

    /* ANIMATED SCANNING LINE */
    .scan-line {
        position: absolute;
        width: 100%;
        height: 2px;
        background: linear-gradient(
            90deg,
            transparent,
            #7188F8,
            transparent
        );
        box-shadow: 0 0 12px #7188F8;
        animation: scan 4s ease-in-out infinite;
    }

    @keyframes scan {
        0% { top: 10%; opacity: 0; }
        15% { opacity: 1; }
        85% { opacity: 1; }
        100% { top: 90%; opacity: 0; }
    }

    .vertebra-label {
        position: absolute;
        right: 12%;
        background: rgba(93, 119, 225, 0.9);
        color: white;
        font-size: 10px;
        font-weight: 700;
        padding: 5px 9px;
        border-radius: 5px;
        animation: glow 2s infinite alternate;
    }

    .v1 { top: 43%; }
    .v2 { top: 54%; }
    .v3 { top: 65%; }

    @keyframes glow {
        from { box-shadow: 0 0 3px #758AF5; }
        to { box-shadow: 0 0 12px #758AF5; }
    }

    .medical-bottom {
        display: flex;
        justify-content: space-between;
        align-items: center;
        color: #7A87A5;
        font-size: 11px;
        margin-top: 20px;
    }

    /* LOGIN HEADER */
    .login-header {
        text-align: center;
        margin-bottom: 22px;
    }

    .login-icon {
        width: 55px;
        height: 55px;
        background: linear-gradient(135deg, #657CF0, #9481E8);
        color: white;
        border-radius: 16px;
        display: flex;
        justify-content: center;
        align-items: center;
        margin: 0 auto 14px;
        font-size: 25px;
        font-weight: bold;
        box-shadow: 0 6px 18px rgba(101,124,240,0.22);
    }

    .login-title {
        color: #29375D;
        font-size: 29px;
        font-weight: 800;
        letter-spacing: -1px;
    }

    .login-subtitle {
        color: #8993AC;
        font-size: 12px;
        margin-top: 5px;
    }

    /* INPUTS */
    div[data-testid="stForm"] label {
        color: #4B587A;
        font-size: 13px;
        font-weight: 600;
    }

    div[data-testid="stForm"] input {
        background: #F8FAFF;
        border: 1px solid #E3E8F3;
        border-radius: 9px;
    }

    div[data-testid="stForm"] input:focus {
        border-color: #7889F4;
        box-shadow: 0 0 0 2px rgba(120,137,244,0.12);
    }

    /* LOGIN BUTTON */
    div[data-testid="stForm"] button[kind="primaryFormSubmit"] {
        background: linear-gradient(110deg, #667CF0, #8978E9);
        border: none;
        border-radius: 9px;
        height: 45px;
        color: white;
        font-weight: 650;
        transition: 0.25s ease;
    }

    div[data-testid="stForm"] button[kind="primaryFormSubmit"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(102,124,240,0.25);
    }

    .login-footer {
        text-align: center;
        color: #A0A9BD;
        font-size: 11px;
        margin-top: 20px;
    }

    /* HIDE SIDEBAR */
    section[data-testid="stSidebar"] {
        display: none;
    }

    @media(max-width: 750px) {
        .medical-panel {
            min-height: 400px;
            padding: 22px;
        }

        .medical-heading {
            font-size: 25px;
        }

        .block-container {
            padding-top: 1.5rem;
        }
    }
    </style>
    """, unsafe_allow_html=True)

    # TWO-COLUMN LAYOUT
    left, right = st.columns([1.15, 0.85], gap="large")

    
    # Load local X-ray image
    xray_base64 = get_xray_base64()

    left, right = st.columns([1.15, 0.85], gap="large")

    xray_base64 = get_xray_base64()

    with left:
        st.markdown(f"""
        <div class="medical-panel">
            <div>
                <span class="medical-label">
                    AI-POWERED DENTAL ASSESSMENT
                </span>
                <div class="medical-heading">
                    Understanding Growth.
                    <br>
                    Supporting Better Decisions.
                </div>
                <p class="medical-description">
                    An intelligent decision support system designed
                    to assist orthodontists in evaluating cervical
                    vertebral maturation through lateral
                    cephalometric radiographs.
                </p>
            </div>
            <div class="xray-container">
                <img
                    src="data:image/png;base64,{xray_base64}"
                    alt="Lateral cephalometric radiograph">
                <div class="scan-line"></div>
                <span class="vertebra-label v1">C2</span>
                <span class="vertebra-label v2">C3</span>
                <span class="vertebra-label v3">C4</span>
            </div>
            <div class="medical-bottom">
                <span>AI Vertebrae Detection</span>
                <span>CS1 — CS6 Classification</span>
            </div>
        </div>
        """, unsafe_allow_html=True)


    with right:
        st.markdown("<div style='height:65px'></div>",
                    unsafe_allow_html=True)

        st.markdown("""
        <div class="login-header">
            <div class="login-icon">✦</div>
            <div class="login-title">CVMaXx</div>
            <div class="login-subtitle">
                Cervical Vertebral Maturation Assessment
            </div>
            <p style="color:#687590; font-size:13px; margin-top:25px;">
                Welcome back! Please sign in to continue.
            </p>
        </div>
        """, unsafe_allow_html=True)

        with st.form("login_form"):
            email = st.text_input(
                "Email Address",
                placeholder="Enter your email"
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password"
            )

            submitted = st.form_submit_button(
                "Sign In  →",
                width="stretch",
                type="primary"
            )

        st.markdown("""
        <div class="login-footer">
            CVMaXx v1.0<br>
            Intelligent Orthodontic Assessment System
        </div>
        """, unsafe_allow_html=True)

    # AUTHENTICATION
    if submitted:
        if not email or not password:
            st.warning("Please enter your email and password.")
            return False

        try:
            supabase = get_supabase()

            response = supabase.auth.sign_in_with_password({
                "email": email,
                "password": password
            })

            user = response.user

            if not user:
                st.error("Login failed. Please try again.")
                return False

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

            st.session_state.auth_user = profile.data
            st.rerun()

        except Exception:
            st.error(
                "Login unsuccessful. Please check your credentials "
                "or contact the administrator."
            )
            return False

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
