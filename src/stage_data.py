# Info for each stage of CVM
STAGE_DATA = {
    "CS1": {
        "description": "Pre-growth",
        "growth_phase": "Pre-growth",
        "interpretation": (
            "The morphological characteristics of C2, C3, and C4 indicate "
            "that the patient is in the pre-growth stage of mandibular development."
        ),
        "concavity": "None / None / None",
        "shape": "Trapezoid / Trapezoid / Trapezoid",
    },

    "CS2": {
        "description": "Acceleration of Growth Begins",
        "growth_phase": "Acceleration of Growth Begins",
        "interpretation": (
            "The morphological characteristics of C2, C3, and C4 indicate "
            "that mandibular growth acceleration has begun."
        ),
        "concavity": "Moderate / Moderate / Moderate",
        "shape": "Rectangular Horizontal / Trapezoidal / Trapezoidal",
    },

    "CS3": {
        "description": "Peak Growth Approaching",
        "growth_phase": "Peak Growth Approaching",
        "interpretation": (
            "The morphological characteristics of C2, C3, and C4 indicate "
            "that the patient is approaching the peak mandibular growth period."
        ),
        "concavity": "Moderate / Deep / Deep",
        "shape": "Trapezoidal / Rectangular Horizontal / Square",
    },

    "CS4": {
        "description": "Peak Growth Passed Recently",
        "growth_phase": "Peak Growth Passed Recently",
        "interpretation": (
            "The morphological characteristics of C2, C3, and C4 indicate "
            "that the peak mandibular growth period has recently passed."
        ),
        "concavity": "Deep / Moderate / Moderate",
        "shape": "Trapezoid / Square / Rectangular Horizontal",
    },

    "CS5": {
        "description": "Growth Deceleration",
        "growth_phase": "Growth Deceleration",
        "interpretation": (
            "The morphological characteristics of C2, C3, and C4 indicate "
            "that mandibular growth is decelerating and approaching completion."
        ),
        "concavity": "Deep / Deep / Deep",
        "shape": "Square / Rectangular Vertical / Rectangular Vertical",
    },

    "CS6": {
        "description": "Growth Completed",
        "growth_phase": "Growth Completed",
        "interpretation": (
            "The morphological characteristics of C2, C3, and C4 indicate "
            "that mandibular growth has essentially been completed."
        ),
        "concavity": "Deep / Deep / Deep",
        "shape": "Rectangular Vertical / Rectangular Vertical / Rectangular Vertical",
    }
}


def get_stage_data(stage):
    """Return the information for a CVM stage."""
    return STAGE_DATA.get(stage, {})
