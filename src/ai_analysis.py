
import os
from io import BytesIO
import streamlit as st
from database.client import get_supabase
from models.ai_model import analyze_xray

@st.dialog("X-ray Preview", width="large")
def show_ai_analysis(patient):

    supabase = get_supabase()

    st.markdown(
        f"""
        <div style="
            background: #EFFBFD;
            border: 1px solid #BFE8EF;
            border-radius: 12px;
            padding: 12px 14px;
            margin-bottom: 18px;
        ">
            <div style="
                font-size: 17px;
                font-weight: 600;
                color: #263238;
            ">
                🧑🏻‍⚕️ &nbsp; {patient['name']}
            </div>
            <div style="
                font-size: 13px;
                color: #78909C;
                margin-top: 4px;
            ">
                Patient ID: {patient['patient_id']}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Retrieve this patient's X-rays
    try:
        response = (
            supabase.table("radiographs")
            .select(
                "xray_id, actual_stage, image_path, "
                "source_filename, uploaded_at"
            )
            .eq("patient_id", patient["patient_id"])
            .order("uploaded_at", desc=True)
            .execute()
        )

        radiographs = response.data or []

    except Exception as e:
        st.error(f"Unable to retrieve X-ray records: {e}")
        return

    if not radiographs:
        st.warning("No X-ray images are available for this patient.")
        return

    # Allow selection when a patient has multiple X-rays
    xray_options = {}

    for xray in radiographs:

        filename = (
            xray.get("source_filename")
            or os.path.basename(xray["image_path"])
        )

        stage = xray.get("actual_stage") or "Unknown"
        uploaded_at = (xray.get("uploaded_at") or "")[:10]

        label = f"{stage} | {filename} | {uploaded_at}"

        if label in xray_options:
            label = f"{label} | {xray['xray_id'][:8]}"

        xray_options[label] = xray

    selected_label = st.selectbox(
        "Select X-ray",
        options=list(xray_options.keys())
    )

    selected_xray = xray_options[selected_label]

    # Download image from private Supabase Storage
    try:
        with st.spinner("Loading X-ray preview..."):

            image_bytes = (
                supabase.storage
                .from_("cvmaxx-radiographs")
                .download(selected_xray["image_path"])
            )

        st.markdown(
            """
            <div style="
                font-size: 15px;
                font-weight: 600;
                color: #37474F;
                margin-top: 12px;
                margin-bottom: 8px;
            ">
                X-ray Preview
            </div>
            """,
            unsafe_allow_html=True
        )

        st.image(image_bytes, width="stretch")

    except Exception as e:
        st.error(f"Unable to load X-ray image: {e}")
        return

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        cancel = st.button("Cancel", width="stretch")

    with col2:
        start = st.button(
            "Start AI Analysis",
            type="primary",
            width="stretch"
        )

    if cancel:
        st.rerun()

    if start:

        try:
            # Get logged-in user
            auth_user = st.session_state.get("auth_user")

            if not auth_user or not auth_user.get("user_id"):
                st.error("Unable to identify the logged-in user.")
                return

            assessed_by = auth_user["user_id"]

            # Prepare image
            extension = os.path.splitext(
                selected_xray.get("source_filename")
                or selected_xray["image_path"]
            )[1].lower()

            content_type = (
                "image/png" if extension == ".png"
                else "image/jpeg"
            )

            image_file = BytesIO(image_bytes)
            image_file.name = (
                selected_xray.get("source_filename")
                or f"xray{extension}"
            )
            image_file.type = content_type
            image_file.seek(0)

            # Run AI analysis
            with st.spinner("AI is analyzing the X-ray..."):
                result = analyze_xray(image_file)

            stage = result.get("stage")
            confidence = result.get("confidence")

            if stage not in [
                "CS1", "CS2", "CS3",
                "CS4", "CS5", "CS6"
            ]:
                st.error("AI returned an invalid CVM stage.")
                return

            if confidence is None:
                st.error("AI confidence value is unavailable.")
                return

            # Save assessment and measurements
            with st.spinner("Saving assessment to database..."):

                assessment_response = (
                    supabase.table("assessments")
                    .insert({
                        "xray_id": selected_xray["xray_id"],
                        "predicted_stage": stage,
                        "confidence": float(confidence),
                        "assessed_by": assessed_by
                    })
                    .execute()
                )

                if not assessment_response.data:
                    raise Exception("Assessment record was not returned.")

                assessment_id = assessment_response.data[0][
                    "assessment_id"
                ]

                # Prepare morphological measurement records
                measurement_records = []

                for item in result.get("concavity_results", []):

                    vertebra = item.get("vertebra")

                    if vertebra not in ["CV2", "CV3", "CV4"]:
                        continue

                    measurements = (
                        item.get("morphological_measurements") or {}
                    )

                    measurement_records.append({
                        "assessment_id": assessment_id,
                        "vertebra": vertebra,
                        "anterior_height_px": measurements.get("AH"),
                        "middle_height_px": measurements.get("MH"),
                        "posterior_height_px": measurements.get("PH"),
                        "width_px": measurements.get("W"),
                        "depth_px": item.get("depth_px"),
                        "concavity": item.get("classification"),
                        "height_width_ratio": None
                    })

                if measurement_records:
                    supabase.table(
                        "morphological_measurements"
                    ).insert(measurement_records).execute()

            # Store results for the Results page
            image_file.seek(0)

            st.session_state["selected_patient"] = patient
            st.session_state["uploaded_xray"] = image_file
            st.session_state["selected_xray_id"] = selected_xray["xray_id"]
            st.session_state["ai_result"] = result
            st.session_state["assessment_id"] = assessment_id
            st.session_state["show_results"] = True

            st.rerun()

        except Exception as e:
            st.error(f"AI analysis or database saving failed: {e}")
