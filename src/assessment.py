
import streamlit as st
import pandas as pd

from database.client import get_supabase
from src.ai_analysis import show_ai_analysis


def show_assessment():

    st.title("CVM Assessment")
    st.write("Select a patient to view details or perform an AI-assisted analysis.")

    supabase = get_supabase()

    # Retrieve patients from Supabase
    try:
        response = (
            supabase.table("patients")
            .select("patient_id, patient_name, created_at")
            .order("patient_name")
            .execute()
        )

        patient_records = response.data or []

        if not patient_records:
            st.info("No patients found in the database.")
            return

        # Retrieve radiograph information for patient counts and latest visits
        radiograph_response = (
            supabase.table("radiographs")
            .select("patient_id, uploaded_at")
            .execute()
        )

        radiograph_records = radiograph_response.data or []

    except Exception as e:
        st.error(f"Unable to retrieve patient information: {e}")
        return

    # Summarise radiographs for each patient
    radiograph_summary = {}

    for record in radiograph_records:
        patient_id = record["patient_id"]

        if patient_id not in radiograph_summary:
            radiograph_summary[patient_id] = {
                "count": 0,
                "last_visit": None
            }

        radiograph_summary[patient_id]["count"] += 1

        uploaded_at = record.get("uploaded_at")

        if uploaded_at:
            current_date = uploaded_at[:10]

            previous_date = radiograph_summary[patient_id]["last_visit"]

            if previous_date is None or current_date > previous_date:
                radiograph_summary[patient_id]["last_visit"] = current_date

    # Create patient records while preserving the existing Series structure
    patients = []

    for record in patient_records:

        patient_id = record["patient_id"]
        summary = radiograph_summary.get(
            patient_id,
            {"count": 0, "last_visit": None}
        )

        patient = pd.Series({
            "patient_id": patient_id,
            "name": record["patient_name"],
            "age": "-",
            "gender": "-",
            "last_visit": summary["last_visit"] or "-",
            "created_at": record.get("created_at"),
            "xray_count": summary["count"]
        })

        patients.append(patient)

    # --------------------------------------------------
    # Patient List
    # --------------------------------------------------

    with st.container(key="patient-card"):

        st.subheader("Patient List")

        search = st.text_input(
            "Search",
            placeholder="🔍 Search by patient name or ID...",
            label_visibility="collapsed"
        )

        if search:
            search = search.lower()

            patients = [
                patient for patient in patients
                if search in str(patient["name"]).lower()
                or search in str(patient["patient_id"]).lower()
            ]

        if not patients:
            st.info("No matching patients found.")
            return

        # Table header
        col1, col2, col3, col4 = st.columns(
            [2.5, 0.8, 1.3, 2.4]
        )

        col1.write("**PATIENT**")
        col2.write("**X-RAYS**")
        col3.write("**LAST VISIT**")

        with col4:
            st.markdown(
                "<div style='text-align:center;'><b>ACTIONS</b></div>",
                unsafe_allow_html=True
            )

        st.markdown(
            "<hr style='margin: 5px 0; border: none; "
            "border-top: 1px solid #D1D5DB;'>",
            unsafe_allow_html=True
        )

        # Patient rows
        for i, patient in enumerate(patients):

            col1, col2, col3, col4 = st.columns(
                [2.5, 0.8, 1.3, 2.4]
            )

            col1.write(
                f"**{patient['name']}**  \n{patient['patient_id']}"
            )

            col2.write(patient["xray_count"])
            col3.write(patient["last_visit"])

            with col4:

                btn1, btn2 = st.columns(2)

                with btn1:
                    if st.button(
                        "View Details",
                        key=f"view_{patient['patient_id']}",
                        width="stretch"
                    ):
                        show_patient_details(patient)

                with btn2:
                    if st.button(
                        "AI Analysis",
                        key=f"ai_{patient['patient_id']}",
                        width="stretch"
                    ):
                        show_ai_analysis(patient)

            if i < len(patients) - 1:
                st.markdown(
                    "<hr style='margin: 5px 0; border: none; "
                    "border-top: 1px solid #E5E7EB;'>",
                    unsafe_allow_html=True
                )


@st.dialog("Patient Details")
def show_patient_details(patient):

    st.markdown(
        f"""
        <div style="
            background-color: #F8FAFC;
            padding: 18px;
            border-radius: 10px;
            margin-bottom: 20px;
        ">
            <div style="
                font-size: 22px;
                font-weight: 700;
                color: #173A72;
            ">
                {patient['name']}
            </div>
            <div style="
                font-size: 14px;
                color: #64748B;
                margin-top: 4px;
            ">
                Patient ID: {patient['patient_id']}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.subheader("Patient Information")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"**Patient Name**  \n{patient['name']}")
        st.markdown(f"**Patient ID**  \n{patient['patient_id']}")

    with col2:
        st.markdown(f"**Age**  \n{patient['age']}")
        st.markdown(f"**Gender**  \n{patient['gender']}")

    st.markdown("---")

    st.subheader("Radiograph Information")

    st.markdown(f"**Total X-rays**  \n{patient['xray_count']}")
    st.markdown(f"**Last Visit**  \n{patient['last_visit']}")
