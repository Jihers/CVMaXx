
import streamlit as st
from datetime import datetime

from database.client import get_supabase
from src.stage_data import get_stage_data
from datetime import datetime
from zoneinfo import ZoneInfo


def format_assessment_date(date_value):
    if isinstance(date_value, str):
        date_value = datetime.fromisoformat(
            date_value.replace("Z", "+00:00")
        )

    malaysia_time = date_value.astimezone(
        ZoneInfo("Asia/Kuala_Lumpur")
    )

    return malaysia_time.strftime("%d %b %Y, %I:%M %p")

def show_history():

    st.title("Assessment History")
    st.write("View and manage previous CVM assessments.")

    supabase = get_supabase()

    # --------------------------------------------------
    # Retrieve Supabase Data
    # --------------------------------------------------

    try:
        assessment_response = (
            supabase.table("assessments")
            .select(
                "assessment_id, xray_id, predicted_stage, "
                "confidence, assessed_by, assessment_date"
            )
            .order("assessment_date", desc=True)
            .execute()
        )

        patient_response = (
            supabase.table("patients")
            .select("patient_id, patient_name")
            .execute()
        )

        radiograph_response = (
            supabase.table("radiographs")
            .select(
                "xray_id, patient_id, actual_stage, "
                "source_filename, image_path"
            )
            .execute()
        )

    except Exception as e:
        st.error(f"Unable to retrieve assessment history: {e}")
        return

    assessments = assessment_response.data or []
    patients = patient_response.data or []
    radiographs = radiograph_response.data or []

    if not assessments:
        st.info("No previous assessments found.")
        return

    # --------------------------------------------------
    # Create Lookup Dictionaries
    # --------------------------------------------------

    patient_lookup = {
        patient["patient_id"]: patient
        for patient in patients
    }

    radiograph_lookup = {
        xray["xray_id"]: xray
        for xray in radiographs
    }

    # Combine assessment, patient and radiograph information
    assessment_history = []

    for assessment in assessments:

        xray = radiograph_lookup.get(assessment["xray_id"])

        if not xray:
            continue

        patient = patient_lookup.get(xray["patient_id"])

        if not patient:
            continue

        stage = assessment.get("predicted_stage")
        stage_info = get_stage_data(stage)

        assessment_history.append({
            "assessment_id": assessment["assessment_id"],
            "xray_id": assessment["xray_id"],
            "patient_id": patient["patient_id"],
            "patient_name": patient["patient_name"],
            "assessment_date": assessment.get("assessment_date"),
            "predicted_stage": stage,
            "actual_stage": xray.get("actual_stage"),
            "confidence": assessment.get("confidence"),
            "growth_phase": stage_info.get("growth_phase", "—"),
            "source_filename": xray.get("source_filename"),
            "image_path": xray.get("image_path")
        })

    if not assessment_history:
        st.info("No assessment records could be matched with patients and X-rays.")
        return

    # --------------------------------------------------
    # View Previous Assessment
    # --------------------------------------------------

    @st.dialog("Previous Assessment", width="large")
    def show_previous_assessment(assessment):

        stage = assessment["predicted_stage"]
        stage_info = get_stage_data(stage)

        confidence = assessment["confidence"]

        confidence_text = (
            f"{float(confidence):.1f}%"
            if confidence is not None
            else "Unavailable"
        )

        formatted_date = format_assessment_date(assessment["assessment_date"])

        # Patient Information
        st.markdown("### Patient Information")

        col1, col2 = st.columns(2)

        with col1:
            st.write(f"**Patient ID:** {assessment['patient_id']}")
            st.write(f"**Name:** {assessment['patient_name']}")

        with col2:
            st.markdown(f"**Assessment Date:** {formatted_date}")
            st.write(f"**X-ray File:** {assessment['source_filename'] or '—'}")

        st.markdown("---")

        # Assessment Information
        st.markdown("### Assessment Information")

        col1, col2 = st.columns(2)

        with col1:
            st.write(f"**Assessment ID:** {assessment['assessment_id']}")
            st.write(f"**Predicted CVM Stage:** {stage}")
            st.write(f"**Growth Phase:** {stage_info.get('growth_phase', '—')}")

        with col2:
            st.write(f"**Confidence:** {confidence_text}")
            st.write(f"**Actual CVM Stage:** {assessment['actual_stage'] or '—'}")

        st.markdown("---")

        # Clinical Report
        st.markdown("### Automated Clinical Report Summary")

        st.write(f"**Predicted CVM Stage:** {stage}")
        st.write(f"**Growth Phase:** {stage_info.get('growth_phase', '—')}")
        st.write(f"**Concavity (C2/C3/C4):** {stage_info.get('concavity', '—')}")
        st.write(f"**Shape (C2/C3/C4):** {stage_info.get('shape', '—')}")
        st.write(f"**Confidence:** {confidence_text}")

        st.write(
            f"**Clinical Interpretation:** "
            f"{stage_info.get('interpretation', 'No interpretation available.')}"
        )

        st.markdown("---")

        # Morphological Measurements
        st.markdown("### Morphological Measurements")

        try:
            measurement_response = (
                supabase.table("morphological_measurements")
                .select(
                    "vertebra, height_px, width_px, depth_px, "
                    "concavity, height_width_ratio"
                )
                .eq("assessment_id", assessment["assessment_id"])
                .execute()
            )

            measurements = measurement_response.data or []

            if measurements:

                measurements = sorted(
                    measurements,
                    key=lambda item: item["vertebra"]
                )

                st.dataframe(
                    [
                        {
                            "Vertebra": item["vertebra"],
                            "Height (px)": item["height_px"],
                            "Width (px)": item["width_px"],
                            "Depth (px)": item["depth_px"],
                            "Concavity": item["concavity"],
                            "Height/Width Ratio": item["height_width_ratio"]
                        }
                        for item in measurements
                    ],
                    hide_index=True,
                    width="stretch"
                )

            else:
                st.info("No morphological measurements have been saved for this assessment.")

        except Exception as e:
            st.warning(f"Unable to retrieve morphological measurements: {e}")

    # --------------------------------------------------
    # Assessment History Card
    # --------------------------------------------------

    with st.container(key="history-card"):

        st.subheader("Assessment History")

        # Search and filter
        col1, col2 = st.columns([3, 1])

        with col1:
            search = st.text_input(
                "Search",
                placeholder="🔍 Search by patient name or ID...",
                label_visibility="collapsed"
            )

        with col2:
            stage_filter = st.selectbox(
                "CVM Stage",
                [
                    "All CVM Stages",
                    "CS1",
                    "CS2",
                    "CS3",
                    "CS4",
                    "CS5",
                    "CS6"
                ],
                label_visibility="collapsed"
            )

        # Apply filters
        filtered_history = assessment_history

        if search:
            search = search.lower()

            filtered_history = [
                item for item in filtered_history
                if search in item["patient_id"].lower()
                or search in item["patient_name"].lower()
            ]

        if stage_filter != "All CVM Stages":
            filtered_history = [
                item for item in filtered_history
                if item["predicted_stage"] == stage_filter
            ]

        if not filtered_history:
            st.info("No matching assessment records found.")
            return

        # --------------------------------------------------
        # Table Header
        # --------------------------------------------------

        col1, col2, col3, col4, col5, col6 = st.columns(
            [2.5, 1.2, 1.2, 1.2, 1.5, 1.5]
        )

        col1.write("**PATIENT ID**  \n**PATIENT NAME**")
        col2.write("**DATE**")
        col3.write("**ACTUAL STAGE**")
        col4.write("**PREDICTED STAGE**")
        col5.write("**GROWTH PHASE**")

        with col6:
            st.markdown(
                "<div style='text-align:center;'><b>ACTIONS</b></div>",
                unsafe_allow_html=True
            )

        st.markdown(
            "<hr style='margin: 5px 0; border: none; "
            "border-top: 1px solid #D1D5DB;'>",
            unsafe_allow_html=True
        )

        # --------------------------------------------------
        # Assessment Rows
        # --------------------------------------------------

        for i, assessment in enumerate(filtered_history):

            col1, col2, col3, col4, col5, col6 = st.columns(
                [2.5, 1.2, 1.2, 1.2, 1.5, 1.5]
            )

            date_value = format_assessment_date( assessment["assessment_date"])

            if date_value:
                date_value = date_value[:10]
            else:
                date_value = "—"

            col1.write(
                f"**{assessment['patient_id']}**  \n"
                f"{assessment['patient_name']}"
            )

            col2.write(date_value)
            col3.write(assessment["actual_stage"] or "—")
            col4.write(assessment["predicted_stage"] or "—")
            col5.write(assessment["growth_phase"])

            with col6:
                if st.button(
                    "View",
                    key=f"history_view_{assessment['assessment_id']}",
                    width="stretch"
                ):
                    show_previous_assessment(assessment)

            if i < len(filtered_history) - 1:
                st.markdown(
                    "<hr style='margin: 5px 0; border: none; "
                    "border-top: 1px solid #E5E7EB;'>",
                    unsafe_allow_html=True
                )
