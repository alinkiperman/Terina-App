"""Represents the patient data currently loaded by the application."""


class PatientModel:
    """Holds the records loaded for the currently selected patient."""

    def __init__(self):
        self.clear()

    def load(
        self,
        overview,
        profile=None,
        analysis=None,
        sessions=None,
        risk_trend=None
    ):
        self.overview = overview
        self.profile = profile
        self.analysis = analysis
        self.sessions = sessions
        self.risk_trend = risk_trend
        self.patient_id = self._first_value(overview, "patient_id")
        return self

    def to_view_data(self):
        return {
            "overview": self.overview,
            "profile": self.profile,
            "analysis": self.analysis,
            "sessions": self.sessions,
            "risk_trend": self.risk_trend,
        }

    def clear(self):
        self.patient_id = None
        self.overview = None
        self.profile = None
        self.analysis = None
        self.sessions = None
        self.risk_trend = None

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
