import streamlit as st
from datetime import datetime


def shape_outline(shape):
    normalized = shape.lower()
    if "horizontal" in normalized:
        points = "15,30 105,30 105,70 15,70"
    elif "vertical" in normalized:
        points = "35,15 85,15 85,85 35,85"
    elif normalized == "square":
        points = None
    else:
        points = "25,20 95,20 105,80 15,80"

    if points is None:
        return '<rect x="30" y="20" width="60" height="60" fill="none" stroke="#246BCE" stroke-width="4"/>'
    return f'<polygon points="{points}" fill="none" stroke="#246BCE" stroke-width="4"/>'


def show_results(patient, uploaded_xray):

    ai_result = st.session_state.get("ai_result", {})
    stage = ai_result.get("stage", patient["stage"])
    confidence = ai_result.get("confidence")

    stage_data = {
        "CS1": {
            "description": "Pre-growth",
            "interpretation": (
                "The morphological characteristics of C2, C3, and C4 indicate "
                "that the patient is in the pre-growth stage of mandibular development."
            ),
            "concavity": "None / None / None",
            "shape": "Trapezoid / Trapezoid / Trapezoid",
        },
        "CS2": {
            "description": "Acceleration of Growth Begins",
            "interpretation": (
                "The morphological characteristics of C2, C3, "
                "and C4 indicate that mandibular growth acceleration "
                "has begun."
            ),
            "concavity": "Moderate / Moderate / Moderate",
            "shape": "Rectangular Horizontal / Trapezoidal / Trapezoidal",
        },

        "CS3": {
            "description": "Peak Growth Approaching",
            "interpretation": (
                "The morphological characteristics of C2, C3, and C4 indicate "
                "that mandibular growth is approaching its peak period."
            ),
            "concavity": "Moderate / Deep / Deep",
            "shape": "Trapezoidal / Rectangular Horizontal / Square",
        },
        "CS4": {
            "description": "Peak Growth Passed Recently",
            "interpretation": (
                "The morphological characteristics of C2, C3, "
                "and C4 indicate that the peak mandibular growth "
                "period has recently passed."
            ),
            "concavity": "Deep / Moderate / Moderate",
            "shape": "Trapezoid / Square / Rectangular Horizontal",
        },

        "CS5": {
            "description": "Growth Deceleration",
            "interpretation": (
                "The morphological characteristics of C2, C3, and C4 indicate "
                "that mandibular growth is decelerating and approaching completion."
            ),
            "concavity": "Deep / Deep / Deep",
            "shape": "Square / Rectangular Vertical / Rectangular Vertical",
        },
        "CS6": {
            "description": "Growth Completed",
            "interpretation": (
                "The morphological characteristics of C2, C3, "
                "and C4 indicate that mandibular growth has "
                "essentially been completed."
            ),
            "concavity": "Deep / Deep / Deep",
            "shape": "Rectangular Vertical / Rectangular Vertical / Rectangular Vertical",
        }
    }

    current_stage = stage_data.get(stage, stage_data["CS4"])
    display_confidence = f"{confidence:.1f}%" if confidence is not None else current_stage["confidence"]

    # ============================================================
    # PAGE STYLING
    # ============================================================

    st.markdown("""
    <style>

    .result-title {
        font-size: 28px;
        font-weight: 700;
        color: #173A72;
        margin-bottom: 4px;
    }

    .result-subtitle {
        font-size: 14px;
        color: #6B7280;
        margin-bottom: 22px;
    }

    .section-card {
        background: #FFFFFF;
        border: 1px solid #DCE3EA;
        border-radius: 12px;
        padding: 18px;
        margin-bottom: 16px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
    }

    .section-card-equal {
        background: #FFFFFF;
        border: 1px solid #DCE3EA;
        border-radius: 12px;
        padding: 18px;
        margin-bottom: 16px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
        height: 100%;
        box-sizing: border-box;
    }

    .section-title {
        font-size: 17px;
        font-weight: 700;
        color: #173A72;
        margin-bottom: 14px;
    }

    .stage-card {
        background: #F1F7FF;
        border: 1px solid #C7DDF7;
        border-radius: 12px;
        padding: 18px;
        text-align: center;
    }

    .stage-label {
        font-size: 14px;
        color: #64748B;
        margin-bottom: 5px;
    }

    .stage-value {
        font-size: 42px;
        font-weight: 700;
        color: #246BCE;
    }

    .stage-description {
        font-size: 14px;
        color: #315B8C;
        margin-top: 4px;
    }

    .confidence {
        font-size: 14px;
        color: #475569;
        margin-top: 10px;
    }

    .interpretation-card {
        background: #F8FAFC;
        border-left: 4px solid #246BCE;
        border-radius: 8px;
        padding: 14px 16px;
        color: #334155;
        font-size: 14px;
        line-height: 1.6;
    }

    .summary-box {
        background: #F4F9FF;
        border: 1px solid #C9DFF5;
        border-radius: 10px;
        padding: 16px;
        line-height: 1.8;
        font-size: 14px;
        color: #334155;
    }

    .measurement-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 14px;
    }

    .measurement-table th {
        background: #F1F5F9;
        color: #334155;
        font-weight: 600;
        padding: 10px;
        text-align: center;
        border: 1px solid #DCE3EA;
    }

    .measurement-table td {
        padding: 10px;
        text-align: center;
        border: 1px solid #DCE3EA;
        color: #475569;
    }

    .measurement-table td:first-child {
        text-align: left;
        font-weight: 600;
    }

    .concavity-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 14px;
    }

    .concavity-table th {
        background: #F1F5F9;
        padding: 10px;
        border: 1px solid #DCE3EA;
        color: #334155;
    }

    .concavity-table td {
        padding: 10px;
        border: 1px solid #DCE3EA;
        text-align: center;
    }

    .deep {
        color: #238636;
        font-weight: 600;
    }

    .moderate {
        color: #D89000;
        font-weight: 600;
    }

    .flat {
        color: #64748B;
        font-weight: 600;
    }

    .concavity-warning {
        color: #B45309;
        font-size: 12px;
        margin-top: 6px;
    }

    .shape-box {
        background: #FAFCFF;
        border: 1px solid #DCE3EA;
        border-radius: 8px;
        padding: 14px;
        text-align: center;
        height: 100%;
    }

    .shape-name {
        font-weight: 600;
        color: #334155;
        margin-bottom: 8px;
    }

    .shape-result {
        color: #2563EB;
        font-weight: 600;
        font-size: 14px;
    }

    .age-reference {
        background: #FFFFFF;
        border: 1px solid #DCE3EA;
        border-radius: 10px;
        padding: 14px;
        margin-top: 10px;
    }

    .result-header {
        position: relative;
        background-color: #0D1E35;
        height: 76px;
        padding: 0 24px;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }

    .result-header-title {
        color: white;
        font-size: 21px;
        font-weight: 700;
    }

    .result-header-info {
        display: flex;
        gap: 35px;
        margin-right: 50px;
    }

    .header-label {
        color: #9CA9B8;
        font-size: 12px;
    }

    .header-value {
        color: white;
        font-size: 14px;
        font-weight: 600;
    }

    .xray-card {
        background: #FFFFFF;
        border: 1px solid #DCE3EA;
        border-radius: 12px;
        padding: 18px;
        margin-bottom: 16px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
    }

    .xray-center {
        display: flex;
        justify-content: center;
        align-items: center;
        width: 100%;
    }

    </style>
    """, unsafe_allow_html=True)


    # ============================================================
    # HEADER
    # ============================================================

    exit_col = st.columns([20, 1])[1]

    with exit_col:
        if st.button("Exit", key="close_results"):
            st.session_state["show_results"] = False
            st.session_state.pop("selected_patient", None)
            st.session_state.pop("uploaded_xray", None)
            st.rerun()

    st.markdown(
        f"""
        <div class="result-header">
            <div class="result-header-title">
                CVM AI Analysis
            </div>
            <div class="result-header-info">
                <div>
                    <div class="header-label">Patient ID</div>
                    <div class="header-value">{patient.iloc[0]}</div>
                </div>
                <div>
                    <div class="header-label">Date</div>
                    <div class="header-value">
                        {datetime.now().strftime("%d %b %Y")}
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # ============================================================
    # 1 & 2. DETECTED X-RAY + CONCAVITY ANALYSIS
    # ============================================================

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        <div class="section-card-equal">
            <div class="section-title">1. Detected Cervical Vertebrae</div>
            <div class="xray-container">
        """, unsafe_allow_html=True)

        
        xray_col = st.columns([1, 2, 1])[1]
        with xray_col:
            ai_result = st.session_state.get("ai_result", {})
            detection_results = ai_result.get("detection_results")

            if detection_results:
                annotated_image = detection_results[0].plot()
                st.image(annotated_image, channels="BGR", width=450)
            else:
                st.image(uploaded_xray, width=450)


        st.markdown("""
            </div>
        </div>
        """, unsafe_allow_html=True)

    
    
    with col2:
        concavity_results = st.session_state.get("manual_concavity_results", [])

        concavity_image = st.session_state.get("manual_concavity_image")

        vertebra_order = ["CV2", "CV3", "CV4"]

        concavity_by_vertebra = {
            item["vertebra"]: item
            for item in concavity_results
            if item["vertebra"] in vertebra_order
        }

        st.markdown("""
        <div class="section-card-equal">
            <div class="section-title">2. Concavity Analysis (CV2–CV4)</div>
        """, unsafe_allow_html=True)

        image_columns = st.columns(3, gap="small")
        for vertebra, image_column in zip(vertebra_order, image_columns):
            item = concavity_by_vertebra.get(vertebra)
            debug_image = item.get("debug_image") if item else None
            with image_column:
                if debug_image is not None:
                    st.image(
                        debug_image,
                        channels="BGR",
                        caption=f"{vertebra} landmarks",
                        width="stretch",
                    )
                else:
                    st.caption(f"{vertebra}: no detected vertebra image available")

        rows = ""
        warnings = []

        for vertebra in vertebra_order:
            item = concavity_by_vertebra.get(vertebra)

            if item and item.get("depth_px") is not None:
                depth_text = f'{item["depth_px"]:.2f} px'
                ratio = item.get("depth_ratio")
                ratio_text = f"{ratio * 100:.1f}%" if ratio is not None else "-"
                classification = item.get("classification", "Unable to Analyse")
            else:
                depth_text = "Unavailable"
                ratio_text = "-"
                classification = "Unable to Analyse"

            if item and item.get("warning"):
                warnings.append(f'{vertebra}: {item["warning"]}')

            css_class = {
                "Deep": "deep",
                "Moderate": "moderate",
                "Flat": "flat",
            }.get(classification, "")

            rows += (
                f"<tr><td>{vertebra}</td><td>{depth_text}</td>"
                f"<td>{ratio_text}</td>"
                f'<td class="{css_class}">{classification}</td></tr>'
            )

        warning_html = "".join(
            f'<div class="concavity-warning">&#9888; {w}</div>' for w in warnings
        )

        st.markdown(f"""
        <table class="concavity-table">
            <thead>
                <tr>
                    <th>Vertebra</th>
                    <th>Depth (px)</th>
                    <th>Depth / Width</th>
                    <th>Classification</th>
                </tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>
        {warning_html}
        <p style="font-size:12px;color:#64748B;margin-top:10px;">
            Depth is the perpendicular distance from the deepest point of the
            inferior border to the line joining its two endpoints. It is an
            experimental estimate in pixels and is not calibrated to millimetres.
        </p>
        </div>
        """, unsafe_allow_html=True)

        concavity_overlay = ai_result.get("concavity_overlay")
        if concavity_overlay is not None:
            st.image(
                concavity_overlay,
                channels="BGR",
                caption=(
                    "Green: inferior border | Yellow: reference line | "
                    "Blue: endpoints | Red: deepest point and depth"
                ),
                use_container_width=True,
            )

    # ============================================================
    # 3 & 4. VERTEBRAL SHAPE + MORPHOLOGICAL MEASUREMENTS
    # ============================================================

    col1, col2 = st.columns(2)

    with col1:
        predicted_shapes = [
            value.strip()
            for value in current_stage["shape"].split("/")
        ]

        st.markdown("""
        <div class="section-card-equal">
            <div class="section-title">3. Vertebral Shape Classification</div>
        """, unsafe_allow_html=True)

        shape_columns = st.columns(3)
        shape_rows = ""
        for vertebra, shape, shape_column in zip(
            ("C2", "C3", "C4"), predicted_shapes, shape_columns
        ):
            with shape_column:
                st.markdown(f"""
                <div style="height:90px;display:flex;align-items:center;justify-content:center;">
                    <svg width="80" height="70" viewBox="0 0 120 100">
                        {shape_outline(shape)}
                    </svg>
                </div>
                <div style="text-align:center;font-size:14px;font-weight:700;color:#334155;">{vertebra}</div>
                <div style="text-align:center;font-size:12px;color:#64748B;margin-top:4px;">{shape}</div>
                """, unsafe_allow_html=True)
            shape_rows += f"<tr><td>{vertebra}</td><td><b>{shape}</b></td></tr>"

        st.markdown(f"""
            <table class="measurement-table" style="margin-top:18px;">
                <tr><th>Vertebra</th><th>Shape</th></tr>
                {shape_rows}
            </table>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        measurement_rows = {}
        for vertebra in ("CV2", "CV3", "CV4"):
            item = concavity_by_vertebra.get(vertebra)
            measurements = item.get("morphological_measurements") if item else None
            measurement_rows[vertebra] = measurements or {}

        def measurement_text(vertebra, key):
            value = measurement_rows[vertebra].get(key)
            return "Unavailable" if value is None else f"{value:.2f} px"

        st.markdown(f"""
        <div class="section-card-equal">
            <div class="section-title">4. Morphological Measurements (px)</div>
            <table class="measurement-table">
                <tr><th>Measurement</th><th>C2</th><th>C3</th><th>C4</th></tr>
                <tr><td>Anterior Height (AH)</td><td>{measurement_text("CV2", "AH")}</td><td>{measurement_text("CV3", "AH")}</td><td>{measurement_text("CV4", "AH")}</td></tr>
                <tr><td>Middle Height (MH)</td><td>{measurement_text("CV2", "MH")}</td><td>{measurement_text("CV3", "MH")}</td><td>{measurement_text("CV4", "MH")}</td></tr>
                <tr><td>Posterior Height (PH)</td><td>{measurement_text("CV2", "PH")}</td><td>{measurement_text("CV3", "PH")}</td><td>{measurement_text("CV4", "PH")}</td></tr>
                <tr><td>Width (W)</td><td>{measurement_text("CV2", "W")}</td><td>{measurement_text("CV3", "W")}</td><td>{measurement_text("CV4", "W")}</td></tr>
            </table>
        </div>
        """, unsafe_allow_html=True)


    # ============================================================
    # 5 + 6. PREDICTED STAGE & GROWTH PHASE
    # ============================================================

    col1, col2 = st.columns(2)

    with col1:

        st.markdown(f"""
        <div class="section-card">
            <div class="section-title">
                5. Predicted CVM Stage
            </div>
            <div class="stage-card">
                <div class="stage-label">
                    Predicted Stage
                </div>
                <div class="stage-value">
                {stage}
            </div>
            <div class="stage-description">
                {current_stage["description"]}
            </div>
            <div class="confidence">
                Confidence: <b>{display_confidence}</b>
            </div>
            </div>
        </div>
        """, unsafe_allow_html=True)


    with col2:

        st.markdown(f"""
        <div class="section-card">
            <div class="section-title">
                6. Growth Phase Interpretation
            </div>
            <div class="interpretation-card">
                <b>{stage} — {current_stage["description"]}</b>
                <br><br>
                {current_stage["interpretation"]}
            </div>
        </div>
        """, unsafe_allow_html=True)


    # ============================================================
    # AGE CORRELATION REFERENCE
    # ============================================================

    with st.expander("Age Correlation Reference"):

        st.markdown("""
        <div class="age-reference">
        <table class="measurement-table">
            <tr>
                <th>Stage</th>
                <th>Approx. Age Range</th>
            </tr>
            <tr>
                <td>CS1</td>
                <td>6–8 years</td>
            </tr>
            <tr>
                <td>CS2</td>
                <td>8–9 years</td>
            </tr>
            <tr>
                <td>CS3</td>
                <td>10–12 years</td>
            </tr>
            <tr>
                <td>CS4</td>
                <td>11–13 years</td>
            </tr>
            <tr>
                <td>CS5</td>
                <td>12–15 years</td>
            </tr>
            <tr>
                <td>CS6</td>
                <td>15 years and above</td>
            </tr>
        </table>
        </div>
        """, unsafe_allow_html=True)

    # ============================================================
    # 7. AUTOMATED CLINICAL REPORT SUMMARY
    # ============================================================

    st.markdown(f"""
    <div class="section-card">
        <div class="section-title">
            7. Automated Clinical Report Summary
        </div>
        <div class="summary-box">
            <b>Predicted CVM Stage:</b> {stage}
            <br>
            <b>Growth Phase:</b> {current_stage["description"]}
            <br>
            <b>Concavity (C2/C3/C4):</b>
            {current_stage["concavity"]}
            <br>
            <b>Shape (C2/C3/C4):</b>
            {current_stage["shape"]}
            <br>
            <b>Confidence:</b> {display_confidence}
            <br>
            <b>Clinical Interpretation:</b>
            {current_stage["interpretation"]}
        </div>
    </div>
    """, unsafe_allow_html=True)