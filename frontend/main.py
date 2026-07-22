import streamlit as st
import cv2
import os
import pandas as pd
from backend.security_logic import SecurityBackend

# Page Config
st.set_page_config(page_title="Hostel Security System", layout="wide")

# Session State for Authentication & User Data
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if "users" not in st.session_state:
    st.session_state.users = {"admin": "admin123"}  # Default login credentials

# ----------------------------------------------------
# PAGE 1: LOGIN & SIGNUP
# ----------------------------------------------------
def login_page():
    st.markdown("<h1 style='text-align: center;'>HOSTEL SECURITY MONITORING SYSTEM</h1>", unsafe_allow_html=True)
    st.markdown("---")

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        tab1, tab2 = st.tabs(["🔑 Login", "📝 Sign Up"])

        with tab1:
            st.subheader("Login to Dashboard")
            user = st.text_input("Username", key="login_user")
            pwd = st.text_input("Password", type="password", key="login_pass")

            if st.button("Login", use_container_width=True):
                if user in st.session_state.users and st.session_state.users[user] == pwd:
                    st.session_state.authenticated = True
                    st.success("Login Successful!")
                    st.rerun()
                else:
                    st.error("Invalid Username or Password")

        with tab2:
            st.subheader("Create New Account")
            new_user = st.text_input("New Username", key="signup_user")
            new_pwd = st.text_input("New Password", type="password", key="signup_pass")
            confirm_pwd = st.text_input("Confirm Password", type="password", key="confirm_pass")

            if st.button("Sign Up", use_container_width=True):
                if not new_user or not new_pwd:
                    st.warning("Please fill all fields.")
                elif new_user in st.session_state.users:
                    st.error("Username already exists!")
                elif new_pwd != confirm_pwd:
                    st.error("Passwords do not match!")
                else:
                    st.session_state.users[new_user] = new_pwd
                    st.success("Account created successfully! Please log in.")

# ----------------------------------------------------
# PAGE 2: DASHBOARD MONITORING
# ----------------------------------------------------
def dashboard_page():
    head_col, logout_col = st.columns([5, 1])
    with head_col:
        st.markdown("# HOSTEL SECURITY MONITORING SYSTEM")
    with logout_col:
        if st.button("Logout"):
            st.session_state.authenticated = False
            st.rerun()

    st.markdown("---")

    # Grid Setup matching wireframe
    left_col, right_col = st.columns([2, 1])

    with left_col:
        st.subheader("🎥 Live Feed")
        frame_window = st.empty()

        sub1, sub2 = st.columns(2)
        with sub1:
            st.subheader("📸 Latest Screenshot")
            screenshot_window = st.empty()

        with sub2:
            st.subheader("📋 Recent Events")
            log_table_window = st.empty()

    with right_col:
        persons_metric = st.empty()
        crowd_status = st.empty()
        restricted_status = st.empty()
        alarm_status = st.empty()
        system_status = st.empty()

    # Initialize Backend
    backend = SecurityBackend()
    camera = cv2.VideoCapture(0)

    run_system = st.checkbox("Start Camera Feed", value=True)

    while run_system:
        success, frame = camera.read()
        if not success:
            st.error("Unable to access webcam.")
            break

        # Process frame via backend
        processed_frame, count, alarm_active, latest_shot = backend.process_frame(frame)

        # Convert BGR (OpenCV) to RGB (Streamlit)
        frame_rgb = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
        frame_window.image(frame_rgb, channels="RGB", use_container_width=True)

        # Update Indicators & Status
        persons_metric.metric("👤 Persons Detected", count)
        crowd_status.info(f"👥 Crowd Status: {'High' if count > 3 else 'Normal'}")
        restricted_status.warning(f"🚷 Restricted Area: {'BREACHED!' if count > 0 else 'Clear'}")
        alarm_status.error(f"🔔 Alarm: {'ACTIVE' if alarm_active else 'OFF'}")
        system_status.success("🟢 System Status: Active")

        # Display Latest Screenshot
        if latest_shot and os.path.exists(latest_shot):
            screenshot_window.image(latest_shot, use_container_width=True)

        # Display Log Data
        if os.path.exists("logs/alerts.csv"):
            try:
                df = pd.read_csv("logs/alerts.csv")
                log_table_window.dataframe(df.tail(5), height=180, use_container_width=True)
            except Exception:
                pass

    camera.release()
    backend.stop_alarm()

# Router
if st.session_state.authenticated:
    dashboard_page()
else:
    login_page()