
import streamlit as st


def show_setting():
    st.title("Settings")
    st.write("Configure CVMaXx system preferences and assessment settings.")

    # General Settings
    with st.container(key="settings-card"):

        st.subheader("General Settings")

        col1, col2 = st.columns(2)

        with col1:
            st.selectbox(
                "Language",
                ["English"],
                help="Select the system language."
            )

        with col2:
            st.selectbox(
                "Date Format",
                ["DD/MM/YYYY"],
                index=0
            )

        st.divider()

        st.subheader("Assessment Settings")

        st.checkbox(
            "Show assessment recommendations",
            value=True,
            help="Display treatment timing recommendations based on the predicted CVM stage."
        )

        st.checkbox(
            "Save assessment history automatically",
            value=True,
            help="Automatically save completed assessments to Assessment History."
        )

    # About CVMaXx
    with st.container(key="about-card"):

        st.subheader("About CVMaXx")

        st.markdown(
            """
            **Cervical Vertebrae Maturation Assessment System v1.0**

            Developed for orthodontic skeletal maturity evaluation
            """
        )

    # Dataset Import - Admin Only
    current_user = st.session_state.get("auth_user", {})

    if current_user.get("role") == "admin":
        st.divider()
        show_dataset_import()


def show_dataset_import():
    from database.import_dataset import import_dataset

    st.subheader("Import X-ray Dataset")

    st.write(
        "Upload a ZIP file containing X-rays named "
        "S1_PATIENT NAME.png through S6_PATIENT NAME.png."
    )

    uploaded_zip = st.file_uploader(
        "Select dataset ZIP",
        type=["zip"],
        key="dataset_zip"
    )

    if uploaded_zip:
        if st.button("Import Dataset", type="primary"):

            with st.spinner("Importing X-ray dataset..."):
                results = import_dataset(uploaded_zip)

            st.success("Import process completed.")

            col1, col2, col3 = st.columns(3)

            col1.metric("Successful", results["successful"])
            col2.metric("Skipped", results["skipped"])
            col3.metric("Failed", results["failed"])

            if results["errors"]:
                with st.expander("View skipped files and errors"):
                    for error in results["errors"]:
                        st.write(error)
