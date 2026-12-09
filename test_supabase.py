
import streamlit as st

st.set_page_config(page_title="CVMaXx Connection Test")

st.title("CVMaXx - Supabase Connection Test")

st.write("Testing Supabase configuration...")

try:
    from database.supabase_client import supabase

    st.success("Supabase client initialized successfully!")

except Exception as e:
    st.error("Supabase initialization failed.")
    st.exception(e)
