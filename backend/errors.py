"""Provides shared validation rules for patient, scan, profile, and result data."""

from numbers import Integral


VALID_SCAN_TYPES = ["Fundus", "OCT", "Fundus, OCT"]
VALID_SEVERITY_LEVELS = ["Low", "Moderate", "High", "Critical"]
VALID_EYE_SIDES = ["Right", "Left"]


# DATA NOT FOUND IN DB
def handle_empty_df(df, message):
    return df


# GET DATA FUNCTIONS -- INVALID INPUT
def validate_patient_id(patient_id):
    patient_id = str(patient_id)

    if len(patient_id) != 4:
        raise ValueError("ID must contain exactly 4 digits")

    for digit in patient_id:
        if not digit.isnumeric():
            raise TypeError("invalid - only numbers are allowed")


def validate_session_id(session_id):
    if not isinstance(session_id, Integral):
        raise TypeError("Session ID must be an integer")


def validate_scan_session_input(patient_id, session_date, scan_type):
    validate_patient_id(patient_id)

    if session_date is None or session_date == "":
        raise ValueError("missing session date")

    if scan_type not in VALID_SCAN_TYPES:
        raise ValueError("Scan type must be Fundus, OCT, or Fundus, OCT")


def validate_boolean_field(value, field_name):
    if value is None:
        raise ValueError(f"{field_name} is required")

    if isinstance(value, bool):
        return int(value)

    if value in [0, 1]:
        return value

    raise ValueError(f"{field_name} must be a boolean value")


def validate_medical_profile_input(diabetes, family_history_diabetes,
                                   hypertension, vision_problems,
                                   previous_eye_disease, profile_date):
    diabetes = validate_boolean_field(diabetes, "diabetes")
    family_history_diabetes = validate_boolean_field(
        family_history_diabetes,
        "family_history_diabetes"
    )
    hypertension = validate_boolean_field(hypertension, "hypertension")
    vision_problems = validate_boolean_field(
        vision_problems,
        "vision_problems"
    )
    previous_eye_disease = validate_boolean_field(
        previous_eye_disease,
        "previous_eye_disease"
    )

    if profile_date is None or profile_date == "":
        raise ValueError("missing profile date")

    return {
        "diabetes": diabetes,
        "family_history_diabetes": family_history_diabetes,
        "hypertension": hypertension,
        "vision_problems": vision_problems,
        "previous_eye_disease": previous_eye_disease,
    }


def validate_severity_level(severity_level):
    if severity_level not in VALID_SEVERITY_LEVELS:
        raise ValueError("Invalid severity level")



# INSERT FUNCTIONS --  INVALID INPUT

# INSERT PATIENT FUNCTION
def validate_patient_input(patient_id, full_name=None, date_of_birth=None,
                           gender=None, phone=None, email=None):
    patient_id = str(patient_id)

    if len(patient_id) != 4:
        raise ValueError("ID must contain exactly 4 digits")

    for digit in patient_id:
        if not digit.isnumeric():
            raise TypeError("invalid - only numbers are allowed")

    if full_name is not None and len(full_name) > 100:
        raise ValueError("Please enter valid full name")

    if gender is not None and gender not in ["Female", "Male", "Other"]:
        raise ValueError("Invalid gender value")

    if phone is not None:
        phone = str(phone)

        for digit in phone:
            if not digit.isnumeric():
                raise TypeError("invalid - only numbers are allowed")

        if len(phone) > 20:
            raise ValueError("phone must contain up to 20 digits")

    if email is not None:
        if "@" not in email or "." not in email:
            raise ValueError("invalid email address")

        if len(email) > 100:
            raise ValueError("invalid email address")


# INSERT ANALYSIS RESULT
def validate_analysis_result_input(session_id, modality, image_name, eye_side,
                                   DME, DR, confidence_score=None):
    if not isinstance(session_id, int):
        raise TypeError("Session ID must be an integer")

    if modality not in ["Fundus", "OCT"]:
        raise ValueError("Modality must be Fundus or OCT")

    if image_name is None or image_name == "":
        raise ValueError("missing image name")

    if eye_side not in VALID_EYE_SIDES:
        raise ValueError("Eye side must be Right or Left")

    if DME not in [0, 1]:
        raise ValueError("DME must be 0 or 1")

    if DR is not None and DR not in ["0", "NPDR", "PDR"]:
        raise ValueError("DR valid values are [0, NPDR, PDR, None]")

    if confidence_score is not None:
        if confidence_score < 0 or confidence_score > 1:
            raise ValueError("confidence score is out of range")
