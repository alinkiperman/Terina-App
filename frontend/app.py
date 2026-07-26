"""Defines the main desktop window and coordinates navigation between screens."""

import tkinter as tk
from urllib.parse import quote
import webbrowser

from frontend import views # Styling and Geometry

WELCOME_DURATION_MS = 3500 # The first WELCOME window


class App(tk.Tk):
    def __init__(self, api):
        if api is None:
            raise ValueError("An API instance is required.")

        super().__init__()
        self.api = api
        self.welcome_after_id = None

        views.configure_style(self)
        self.title("")
        self.geometry("1000x650")
        self.minsize(850, 560)
        self.protocol("WM_DELETE_WINDOW", self.close)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.frames = {
            "welcome": views.WelcomeFrame(self),
            "home": views.DoctorHomeFrame(self),
            "view_patient": views.PatientSearchFrame(self),
            "insert_patient": views.InsertPatientFrame(self),
            "insert_scan_session": views.InsertScanSessionFrame(self),
            "patient_details": views.PatientDetailsFrame(self),
        }

        self.welcome_frame = self.frames["welcome"]
        self.home_frame = self.frames["home"]
        self.search_frame = self.frames["view_patient"]
        self.insert_patient_frame = self.frames["insert_patient"]
        self.insert_scan_frame = self.frames["insert_scan_session"]
        self.details_frame = self.frames["patient_details"]

        self.show_welcome()

    def load_patient(self, patient_id):
        patient_data, error_message = self.api.get_patient_details(
            patient_id
        )

        if error_message:
            self.search_frame.show_message(error_message)
            return

        self.details_frame.show_patient_data(
            patient_data["overview"],
            patient_data["profile"],
            patient_data["analysis"],
            patient_data["sessions"],
            patient_data["risk_trend"]
        )
        self.change_frame("patient_details", padx=12, pady=12)

    def insert_patient(self, patient_id, full_name=None, date_of_birth=None,
                       gender=None, phone=None, email=None):
        return self.api.insert_patient(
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
        return self.api.insert_scan_session_with_medical_profile(
            patient_id,
            session_date,
            scan_type,
            diabetes,
            family_history_diabetes,
            hypertension,
            vision_problems,
            previous_eye_disease
        )

    def open_session_details(self, session_id, preserve_patient=False):
        session_data, error_message = self.api.get_session_summary(
            session_id
        )

        if error_message:
            self.details_frame.show_message(error_message)
            self.change_frame("patient_details", padx=12, pady=12)
            return

        self.details_frame.show_session_data(
            session_data,
            preserve_patient=preserve_patient
        )
        self.change_frame("patient_details", padx=12, pady=12)

    def load_high_risk_cases(self):
        return self.api.get_high_risk_cases()

    def load_dashboard_cases(self, severity_levels=None, session_date=None,
                             min_age=None, max_age=None,
                             review_status=None, scan_type=None,
                             min_risk_score=None, max_risk_score=None,
                             has_dme=None, has_dr=None):
        return self.api.get_dashboard_cases(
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

    def load_dashboard_summary(self):
        return self.api.get_dashboard_summary()

    def send_medical_summary_email(self, patient_email, scan_information):
        session_id = scan_information.get("session_id")

        if not patient_email or session_id is None:
            return False

        session_data, error_message = self.api.get_session_summary(
            session_id
        )
        if error_message:
            return False

        body = views.medical_summary_email_body(session_data)

        if not body:
            return False

        subject = "Medical Summary"

        mail_url = (
            f"mailto:{patient_email}"
            f"?subject={quote(subject)}"
            f"&body={quote(body)}"
        )
        webbrowser.open(mail_url)
        return True

    def contact_patient(self, patient_phone):
        if patient_phone:
            webbrowser.open(f"tel:{quote(str(patient_phone))}")
            return True

        return False

    def show_welcome(self):
        self.change_frame("welcome")
        self.welcome_frame.start()
        self.welcome_after_id = self.after(
            WELCOME_DURATION_MS,
            self.finish_welcome
        )

    def finish_welcome(self):
        self.welcome_after_id = None
        self.welcome_frame.stop()
        self.show_home()

    def show_home(self):
        self.change_frame("home")
        self.home_frame.load_cases()

    def show_search(self):
        self.change_frame("view_patient")

    def show_insert_patient(self):
        self.change_frame("insert_patient")

    def show_insert_scan(self):
        self.insert_scan_frame.refresh_session_date()
        self.change_frame("insert_scan_session")

    def change_frame(self, frame_name, **grid_options):
        self.hide_frames()
        frame = self.frames[frame_name]
        options = {"row": 0, "column": 0, "sticky": "nsew"}
        options.update(grid_options)
        frame.grid(**options)

    def hide_frames(self):
        for frame in self.frames.values():
            frame.grid_forget()

    def close(self):
        if self.welcome_after_id is not None:
            self.after_cancel(self.welcome_after_id)
            self.welcome_after_id = None
        self.destroy()
