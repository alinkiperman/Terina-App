"""Coordinates scan, dashboard, and result operations across application layers."""

from backend.errors import (
    validate_analysis_result_input,
    validate_medical_profile_input,
    validate_patient_id,
    validate_scan_session_input,
    validate_session_id,
    validate_severity_level,
)


class ScanController:
    """Coordinates scan queries, scan data and application state."""

    def __init__(self, scan_model, queries, state):
        self.model = scan_model
        self.queries = queries
        self.state = state

    def _patient_exists(self, patient_id):
        if not patient_id:
            return "Please enter a patient ID."

        try:
            validate_patient_id(patient_id)
            overview = self.queries.get_patient_overview(patient_id)
        except (TypeError, ValueError) as error:
            return str(error)
        except Exception:
            return "Patient data could not be loaded."

        if overview.empty:
            return "Patient was not found."

        return None

    def get_scan_sessions(self, patient_id):
        error_message = self._patient_exists(patient_id)
        if error_message:
            return None, error_message

        try:
            sessions = self.queries.get_patient_scan_sessions(patient_id)
            return sessions, None
        except Exception:
            return None, "Scan sessions could not be loaded."

    def get_analysis_results(self, patient_id):
        error_message = self._patient_exists(patient_id)
        if error_message:
            return None, error_message

        try:
            results = self.queries.get_patient_analysis_results(patient_id)
            return results, None
        except Exception:
            return None, "Analysis results could not be loaded."

    def get_high_risk_cases(self):
        try:
            cases, count = self.queries.get_high_risk_cases()
            return cases, count, None
        except Exception:
            return None, 0, "High-risk cases could not be loaded."

    def get_dashboard_cases(
        self,
        severity_levels=None,
        session_date=None,
        min_age=None,
        max_age=None,
        review_status=None,
        scan_type=None,
        min_risk_score=None,
        max_risk_score=None,
        has_dme=None,
        has_dr=None
    ):
        try:
            for severity_level in severity_levels or []:
                validate_severity_level(severity_level)

            cases = self.queries.get_dashboard_cases(
                severity_levels=severity_levels,
                session_date=session_date,
                min_age=min_age,
                max_age=max_age,
                review_status=review_status,
                scan_type=scan_type,
                min_risk_score=min_risk_score,
                max_risk_score=max_risk_score,
                has_dme=has_dme,
                has_dr=has_dr
            )
            return cases, len(cases), None
        except (TypeError, ValueError) as error:
            return None, 0, str(error)
        except Exception:
            return None, 0, "Clinical cases could not be loaded."

    def get_dashboard_summary(self):
        try:
            return self.queries.get_dashboard_summary(), None
        except Exception:
            return None, "Dashboard summary could not be loaded."

    def get_session_summary(self, session_id):
        try:
            validate_session_id(session_id)
            summary = self.queries.get_session_summary(session_id)
        except (TypeError, ValueError) as error:
            return None, str(error)
        except Exception:
            return None, "Session details could not be loaded."

        patient = summary.get("patient") if summary else None
        if patient is None or patient.empty:
            return None, "Scan session was not found."

        self.model.load(
            patient=patient,
            medical_profile=summary.get("medical_profile"),
            analysis_results=summary.get("analysis_results"),
            eye_interpretation=summary.get("eye_interpretation"),
            clinical_summary=summary.get("clinical_summary")
        )
        self.state.set_session(self.model)
        return self.model.to_view_data(), None

    def insert_scan_session_with_medical_profile(
        self,
        patient_id,
        session_date,
        scan_type,
        diabetes,
        family_history_diabetes,
        hypertension,
        vision_problems,
        previous_eye_disease
    ):
        try:
            validate_scan_session_input(patient_id, session_date, scan_type)
            profile_values = validate_medical_profile_input(
                diabetes,
                family_history_diabetes,
                hypertension,
                vision_problems,
                previous_eye_disease,
                session_date
            )
            session_id, profile_id = (
                self.queries.insert_scan_session_with_medical_profile(
                    patient_id=patient_id,
                    session_date=session_date,
                    scan_type=scan_type,
                    diabetes=profile_values["diabetes"],
                    family_history_diabetes=profile_values[
                        "family_history_diabetes"
                    ],
                    hypertension=profile_values["hypertension"],
                    vision_problems=profile_values["vision_problems"],
                    previous_eye_disease=profile_values[
                        "previous_eye_disease"
                    ]
                )
            )
            return session_id, profile_id, None
        except (TypeError, ValueError, RuntimeError) as error:
            return None, None, str(error)
        except Exception:
            return (
                None,
                None,
                "Scan session and medical profile could not be inserted."
            )

    def insert_analysis_result(
        self,
        session_id,
        modality,
        image_name,
        eye_side,
        dme,
        dr,
        confidence_score=None
    ):
        try:
            validate_analysis_result_input(
                session_id,
                modality,
                image_name,
                eye_side,
                dme,
                dr,
                confidence_score
            )
            result_id = self.queries.insert_analysis_result(
                session_id=session_id,
                modality=modality,
                image_name=image_name,
                eye_side=eye_side,
                DME=dme,
                DR=dr,
                confidence_score=confidence_score
            )
            return result_id, None
        except (TypeError, ValueError, RuntimeError) as error:
            return None, str(error)
        except Exception:
            return None, "Analysis result could not be inserted."
