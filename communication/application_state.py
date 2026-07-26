"""Stores only the patient and scan-session objects active in the application."""


class ApplicationState:
    """Stores only the patient and scan session active in the application."""

    def __init__(self):
        self.current_patient = None
        self.current_session = None

    @property
    def current_patient_id(self):
        if self.current_patient is not None:
            return self.current_patient.patient_id

        if self.current_session is not None:
            return self.current_session.patient_id

        return None

    @property
    def current_session_id(self):
        if self.current_session is None:
            return None

        return self.current_session.session_id

    def set_patient(self, patient):
        self.clear_session()
        self.current_patient = patient

    def set_session(self, session):
        patient_id = self.current_patient_id
        session_patient_id = session.patient_id

        if (
            self.current_patient is not None
            and patient_id is not None
            and session_patient_id is not None
            and str(patient_id) != str(session_patient_id)
        ):
            self.clear_patient()

        self.current_session = session

    def clear_patient(self):
        if self.current_patient is not None:
            self.current_patient.clear()
        self.current_patient = None

    def clear_session(self):
        if self.current_session is not None:
            self.current_session.clear()
        self.current_session = None

    def clear(self):
        self.clear_session()
        self.clear_patient()
