"""Represents the scan-session data currently loaded by the application."""


class ScanModel:
    """Holds the records loaded for the currently selected scan session."""

    def __init__(self):
        self.clear()

    def load(
        self,
        patient,
        medical_profile=None,
        analysis_results=None,
        eye_interpretation=None,
        clinical_summary=None
    ):
        self.patient = patient
        self.medical_profile = medical_profile
        self.analysis_results = analysis_results
        self.eye_interpretation = eye_interpretation
        self.clinical_summary = clinical_summary
        self.patient_id = self._first_value(patient, "patient_id")
        self.session_id = self._first_value(patient, "session_id")
        return self

    def to_view_data(self):
        return {
            "patient": self.patient,
            "medical_profile": self.medical_profile,
            "analysis_results": self.analysis_results,
            "eye_interpretation": self.eye_interpretation,
            "clinical_summary": self.clinical_summary,
        }

    def clear(self):
        self.patient_id = None
        self.session_id = None
        self.patient = None
        self.medical_profile = None
        self.analysis_results = None
        self.eye_interpretation = None
        self.clinical_summary = None

    @staticmethod
    def _first_value(records, field_name):
        if records is None:
            return None

        if isinstance(records, dict):
            return records.get(field_name)

        if getattr(records, "empty", True):
            return None

        if field_name not in records.columns:
            return None

        return records.iloc[0][field_name]
