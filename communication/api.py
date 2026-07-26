"""Exposes the single public interface used by the frontend.
It delegates each request to the appropriate controller."""


class AppAPI:
    """Public interface used by the frontend."""

    def __init__(self, patient_controller, scan_controller, state):
        if patient_controller is None or scan_controller is None:
            raise ValueError("Controller instances are required.")
        if state is None:
            raise ValueError("An application state instance is required.")

        self.patient = patient_controller
        self.scan = scan_controller
        self.state = state

    def current_patient(self):
        if self.state.current_patient is None:
            return None
        return self.state.current_patient.to_view_data()

    def current_session(self):
        if self.state.current_session is None:
            return None
        return self.state.current_session.to_view_data()

    def current_patient_id(self):
        return self.state.current_patient_id

    def current_session_id(self):
        return self.state.current_session_id

    def clear_state(self):
        self.state.clear()

    def get_patient(self, patient_id):
        return self.patient.get_patient(patient_id)

    def get_scan_sessions(self, patient_id):
        return self.scan.get_scan_sessions(patient_id)

    def get_latest_medical_profile(self, patient_id):
        return self.patient.get_latest_medical_profile(patient_id)

    def get_analysis_results(self, patient_id):
        return self.scan.get_analysis_results(patient_id)

    def get_patient_details(self, patient_id):
        return self.patient.get_patient_details(patient_id)

    def get_high_risk_cases(self):
        return self.scan.get_high_risk_cases()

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
        return self.scan.get_dashboard_cases(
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

    def get_dashboard_summary(self):
        return self.scan.get_dashboard_summary()

    def get_session_summary(self, session_id):
        return self.scan.get_session_summary(session_id)

    def insert_patient(
        self,
        patient_id,
        full_name=None,
        date_of_birth=None,
        gender=None,
        phone=None,
        email=None
    ):
        return self.patient.insert_patient(
            patient_id,
            full_name,
            date_of_birth,
            gender,
            phone,
            email
        )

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
        return self.scan.insert_scan_session_with_medical_profile(
            patient_id,
            session_date,
            scan_type,
            diabetes,
            family_history_diabetes,
            hypertension,
            vision_problems,
            previous_eye_disease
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
        return self.scan.insert_analysis_result(
            session_id,
            modality,
            image_name,
            eye_side,
            dme,
            dr,
            confidence_score
        )
