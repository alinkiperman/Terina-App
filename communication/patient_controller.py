"""Coordinates patient operations between queries, models, state, and the API."""

from backend.errors import validate_patient_id, validate_patient_input


class PatientController:
    """Coordinates patient queries, patient data and application state."""

    def __init__(self, patient_model, queries, state):
        self.model = patient_model
        self.queries = queries
        self.state = state

    def _get_patient_overview(self, patient_id):
        if not patient_id:
            return None, "Please enter a patient ID."

        try:
            validate_patient_id(patient_id)
            overview = self.queries.get_patient_overview(patient_id)
        except (TypeError, ValueError) as error:
            return None, str(error)
        except Exception:
            return None, "Patient data could not be loaded."

        if overview.empty:
            return None, "Patient was not found."

        return overview, None

    def get_patient(self, patient_id):
        overview, error_message = self._get_patient_overview(patient_id)
        if error_message:
            return None, error_message

        self.model.load(overview)
        self.state.set_patient(self.model)
        return overview, None

    def get_latest_medical_profile(self, patient_id):
        _, error_message = self._get_patient_overview(patient_id)
        if error_message:
            return None, error_message

        try:
            profile = self.queries.get_latest_medical_profile(patient_id)
            return profile, None
        except Exception:
            return None, "Medical profile could not be loaded."

    def get_patient_details(self, patient_id):
        overview, error_message = self._get_patient_overview(patient_id)
        if error_message:
            return None, error_message

        try:
            self.model.load(
                overview=overview,
                profile=self.queries.get_latest_medical_profile(patient_id),
                analysis=self.queries.get_patient_analysis_results(patient_id),
                sessions=self.queries.get_patient_scan_sessions(patient_id),
                risk_trend=self.queries.get_patient_risk_trend(patient_id)
            )
            self.state.set_patient(self.model)
            return self.model.to_view_data(), None
        except Exception:
            return None, "Patient details could not be loaded."

    def insert_patient(
        self,
        patient_id,
        full_name=None,
        date_of_birth=None,
        gender=None,
        phone=None,
        email=None
    ):
        try:
            validate_patient_input(
                patient_id,
                full_name,
                date_of_birth,
                gender,
                phone,
                email
            )
            inserted_patient_id = self.queries.insert_patient(
                patient_id,
                full_name,
                date_of_birth,
                gender,
                phone,
                email
            )
            return inserted_patient_id, None
        except (TypeError, ValueError, RuntimeError) as error:
            return None, str(error)
        except Exception:
            return None, "Patient could not be inserted."
