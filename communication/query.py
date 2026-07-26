"""Contains the SQL retrieval and insertion gateway used by the controllers."""

import pandas as pd
import mysql.connector
from datetime import date


from backend.tables import build_analysis_result
from backend.errors import (
    handle_empty_df,
)


class DataQueries:
    def __init__(self, connection):
        if connection is None:
            raise ValueError("A database connection is required.")

        self.connection = connection

        self.df_patient = pd.DataFrame()
        self.df_scan_sessions = pd.DataFrame()
        self.df_analysis_results = pd.DataFrame()
        self.df_high_risk_cases = pd.DataFrame()
        self.df_medical_profile = pd.DataFrame()

    def run_query(self, query, params=None):
        cursor = self.connection.cursor()
        try:
            cursor.execute(query, params or ())
            results = cursor.fetchall()
            return pd.DataFrame(results, columns=cursor.column_names)
        finally:
            cursor.close()

    def execute_command(self, query, params=None, commit=True):
        cursor = self.connection.cursor()
        try:
            cursor.execute(query, params or ())
            if commit:
                self.connection.commit()
            return cursor.lastrowid
        except Exception:
            if commit:
                self.connection.rollback()
            raise
        finally:
            cursor.close()

    def close(self):
        if self.connection is None:
            return

        self.connection.close()
        self.connection = None

    # Patient and session views

    def get_patient_by_id(self, patient_id):
        query = """
        SELECT *
        FROM Patient
        WHERE patient_id = %s
        """

        self.df_patient = self.run_query(query, (patient_id,))
        return handle_empty_df(self.df_patient, "Patient was not found")

    def get_patient_scan_sessions(self, patient_id):
        query = """
        SELECT *
        FROM Scan_Session
        WHERE patient_id = %s
        ORDER BY session_date DESC, session_id DESC
        """

        self.df_scan_sessions = self.run_query(query, (patient_id,))
        return handle_empty_df(self.df_scan_sessions, "Scan session was not found")

    def get_patient_overview(self, patient_id):
        query = """
        SELECT
            p.patient_id,
            p.full_name,
            p.date_of_birth,
            p.gender,
            p.phone,
            p.email,
            latest_session.session_id,
            latest_session.session_date,
            latest_session.scan_type,
            MAX(a.risk_score) AS latest_risk_score,
            CASE MAX(
                CASE a.severity_level
                    WHEN 'Critical' THEN 4
                    WHEN 'High' THEN 3
                    WHEN 'Moderate' THEN 2
                    WHEN 'Low' THEN 1
                    ELSE 0
                END
            )
                WHEN 4 THEN 'Critical'
                WHEN 3 THEN 'High'
                WHEN 2 THEN 'Moderate'
                WHEN 1 THEN 'Low'
                ELSE NULL
            END AS latest_severity_level
        FROM Patient p
        LEFT JOIN (
            SELECT ss.*
            FROM Scan_Session ss
            INNER JOIN (
                SELECT patient_id, MAX(session_date) AS latest_date
                FROM Scan_Session
                GROUP BY patient_id
            ) latest
                ON ss.patient_id = latest.patient_id
               AND ss.session_date = latest.latest_date
        ) latest_session
            ON p.patient_id = latest_session.patient_id
        LEFT JOIN Analysis_Results a
            ON latest_session.session_id = a.session_id
        WHERE p.patient_id = %s
        GROUP BY
            p.patient_id,
            p.full_name,
            p.date_of_birth,
            p.gender,
            p.phone,
            p.email,
            latest_session.session_id,
            latest_session.session_date,
            latest_session.scan_type
        """

        return handle_empty_df(
            self.run_query(query, (patient_id,)),
            "Patient overview was not found"
        )

    # Clinical dashboard views - USED AS FILTER FUNCTION

    def get_dashboard_cases(self, min_risk_score=None, max_risk_score=None,
                            severity_levels=None, session_date=None,
                            min_age=None, max_age=None, review_status=None,
                            scan_type=None, has_dme=None, has_dr=None,
                            risk_gap_threshold=50):
        conditions = []
        params = [risk_gap_threshold]

        if min_risk_score is not None:
            conditions.append("dashboard.max_risk_score >= %s")
            params.append(min_risk_score)

        if max_risk_score is not None:
            conditions.append("dashboard.max_risk_score <= %s")
            params.append(max_risk_score)

        if severity_levels:
            placeholders = ", ".join(["%s"] * len(severity_levels))
            conditions.append(
                f"dashboard.max_severity_level IN ({placeholders})"
            )
            params.extend(severity_levels)

        if session_date is not None:
            conditions.append("dashboard.session_date = %s")
            params.append(session_date)

        if min_age is not None:
            conditions.append("dashboard.patient_age >= %s")
            params.append(min_age)

        if max_age is not None:
            conditions.append("dashboard.patient_age <= %s")
            params.append(max_age)

        if review_status:
            conditions.append("dashboard.review_status = %s")
            params.append(review_status)

        if scan_type:
            conditions.append("dashboard.scan_type LIKE %s")
            params.append(f"%{scan_type}%")

        if has_dme is True:
            conditions.append("dashboard.dme_findings > 0")
        elif has_dme is False:
            conditions.append(
                "dashboard.analyzed_images > 0 "
                "AND dashboard.dme_findings = 0"
            )

        if has_dr is True:
            conditions.append("dashboard.dr_findings > 0")
        elif has_dr is False:
            conditions.append(
                "dashboard.analyzed_images > 0 "
                "AND dashboard.dr_findings = 0"
            )

        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        query = f"""
        SELECT dashboard.*
        FROM (
            SELECT
                p.patient_id,
                p.full_name,
                p.date_of_birth,
                TIMESTAMPDIFF(
                    YEAR,
                    p.date_of_birth,
                    CURDATE()
                ) AS patient_age,
                p.gender,
                p.phone,
                p.email,
                s.session_id,
                s.session_date,
                s.scan_type,
                MAX(a.risk_score) AS max_risk_score,
                CASE MAX(
                    CASE a.severity_level
                        WHEN 'Critical' THEN 4
                        WHEN 'High' THEN 3
                        WHEN 'Moderate' THEN 2
                        WHEN 'Low' THEN 1
                        ELSE 0
                    END
                )
                    WHEN 4 THEN 'Critical'
                    WHEN 3 THEN 'High'
                    WHEN 2 THEN 'Moderate'
                    WHEN 1 THEN 'Low'
                    ELSE NULL
                END AS max_severity_level,
                SUM(
                    CASE WHEN a.DME = 1 THEN 1 ELSE 0 END
                ) AS dme_findings,
                SUM(
                    CASE
                        WHEN a.DR IN ('NPDR', 'PDR') THEN 1
                        ELSE 0
                    END
                ) AS dr_findings,
                COUNT(a.result_id) AS analyzed_images,
                CASE
                    WHEN COUNT(a.result_id) = 0 THEN 'No Analysis'
                    WHEN EXISTS (
                        SELECT 1
                        FROM Analysis_Results conflict
                        WHERE conflict.session_id = s.session_id
                        GROUP BY conflict.modality, conflict.eye_side
                        HAVING COUNT(conflict.result_id) > 1
                           AND MAX(conflict.risk_score)
                               - MIN(conflict.risk_score) >= %s
                    ) THEN 'Review Required'
                    ELSE 'Interpretable'
                END AS review_status,
                (
                    SELECT result.clinical_summary
                    FROM Analysis_Results result
                    WHERE result.session_id = s.session_id
                    ORDER BY result.risk_score DESC, result.result_id DESC
                    LIMIT 1
                ) AS clinical_summary
            FROM Patient p
            INNER JOIN Scan_Session s
                ON p.patient_id = s.patient_id
            LEFT JOIN Analysis_Results a
                ON s.session_id = a.session_id
            GROUP BY
                p.patient_id,
                p.full_name,
                p.date_of_birth,
                p.gender,
                p.phone,
                p.email,
                s.session_id,
                s.session_date,
                s.scan_type
        ) AS dashboard
        {where_clause}
        ORDER BY
            dashboard.max_risk_score DESC,
            dashboard.session_date DESC
        """

        return self.run_query(query, params)

    def get_dashboard_summary(self):
        cases = self.get_dashboard_cases()

        if cases.empty:
            return {
                "all": 0,
                "today": 0,
                "review": 0,
            }

        today = date.today()
        today_count = 0

        for session_date in cases["session_date"]:
            if hasattr(session_date, "date"):
                session_date = session_date.date()
            else:
                try:
                    session_date = date.fromisoformat(str(session_date)[:10])
                except ValueError:
                    session_date = None

            if session_date == today:
                today_count += 1

        review_count = int(
            (cases["review_status"] == "Review Required").sum()
        )
        return {
            "all": len(cases),
            "today": today_count,
            "review": review_count,
        }

    def get_high_risk_cases(self):
        self.df_high_risk_cases = self.get_dashboard_cases(
            min_risk_score=80,
            severity_levels=["High", "Critical"]
        )
        count = len(self.df_high_risk_cases)

        return self.df_high_risk_cases, count

    def get_patients_by_severity(self, severity_level):
        return self.get_dashboard_cases(
            min_risk_score=None,
            severity_levels=[severity_level]
        )

    # Analysis and medical profile views

    def get_patient_analysis_results(self, patient_id):
        query = """
        SELECT
            p.patient_id,
            s.session_id,
            s.session_date,
            s.scan_type,
            a.result_id,
            a.modality,
            a.image_name,
            a.eye_side,
            a.DME,
            a.DR,
            a.confidence_score,
            a.risk_score,
            a.severity_level,
            a.clinical_summary,
            a.recommendation,
            a.analysis_date
        FROM Patient p
        INNER JOIN Scan_Session s
            ON p.patient_id = s.patient_id
        INNER JOIN Analysis_Results a
            ON s.session_id = a.session_id
        WHERE p.patient_id = %s
        ORDER BY s.session_date DESC, a.risk_score DESC
        """

        self.df_analysis_results = self.run_query(query, (patient_id,))
        return handle_empty_df(
            self.df_analysis_results,
            "No analysis results were found for this patient"
        )

    def get_session_analysis_results(self, session_id):
        query = """
        SELECT
            result_id,
            session_id,
            modality,
            image_name,
            eye_side,
            DME,
            DR,
            confidence_score,
            risk_score,
            severity_level,
            clinical_summary,
            recommendation,
            analysis_date
        FROM Analysis_Results
        WHERE session_id = %s
        ORDER BY risk_score DESC, modality, eye_side
        """

        return handle_empty_df(
            self.run_query(query, (session_id,)),
            "No analysis results were found for this session"
        )

# Interpretation for same eye for same session based on threshold
    def get_session_eye_interpretation(self, session_id, risk_gap_threshold=50):
        query = """
        SELECT
            session_id,
            modality,
            eye_side,
            COUNT(result_id) AS image_count,
            MIN(risk_score) AS min_risk_score,
            MAX(risk_score) AS max_risk_score,
            MAX(risk_score) - MIN(risk_score) AS risk_gap,
            CASE MAX(
                CASE severity_level
                    WHEN 'Critical' THEN 4
                    WHEN 'High' THEN 3
                    WHEN 'Moderate' THEN 2
                    WHEN 'Low' THEN 1
                    ELSE 0
                END
            )
                WHEN 4 THEN 'Critical'
                WHEN 3 THEN 'High'
                WHEN 2 THEN 'Moderate'
                WHEN 1 THEN 'Low'
                ELSE NULL
            END AS final_severity_level,
            CASE
                WHEN COUNT(result_id) > 1
                 AND MAX(risk_score) - MIN(risk_score) >= %s
                    THEN 'Repeat Scan Required'
                ELSE 'Interpretable'
            END AS interpretation_status,
            CASE
                WHEN COUNT(result_id) > 1
                 AND MAX(risk_score) - MIN(risk_score) >= %s
                    THEN 'Conflicting results were detected in the same eye and scan type. Repeat scan is recommended before clinical decision.'
                ELSE MAX(recommendation)
            END AS final_recommendation
        FROM Analysis_Results
        WHERE session_id = %s
        GROUP BY session_id, modality, eye_side
        ORDER BY max_risk_score DESC, modality, eye_side
        """

        return handle_empty_df(
            self.run_query(query, (
                risk_gap_threshold,
                risk_gap_threshold,
                session_id
            )),
            "Eye-level interpretation was not found for this session"
        )

    def get_latest_medical_profile(self, patient_id):
        query = """
        SELECT
            mp.*,
            ss.session_date,
            ss.scan_type
        FROM Medical_Profile mp
        INNER JOIN Scan_Session ss
            ON mp.session_id = ss.session_id
        WHERE ss.patient_id = %s
        ORDER BY mp.profile_date DESC, ss.session_id DESC
        LIMIT 1
        """

        self.df_medical_profile = self.run_query(query, (patient_id,))
        return handle_empty_df(
            self.df_medical_profile,
            "Medical profile was not found"
        )

    def get_medical_profile_by_session(self, session_id):
        query = """
        SELECT
            mp.*,
            ss.session_date,
            ss.scan_type
        FROM Medical_Profile mp
        INNER JOIN Scan_Session ss
            ON mp.session_id = ss.session_id
        WHERE mp.session_id = %s
        """

        self.df_medical_profile = self.run_query(query, (session_id,))
        return handle_empty_df(
            self.df_medical_profile,
            "Medical profile was not found for this session"
        )

    def get_patient_risk_trend(self, patient_id):
        query = """
        SELECT
            s.session_id,
            s.session_date,
            MAX(a.risk_score) AS max_risk_score,
            CASE MAX(
                CASE a.severity_level
                    WHEN 'Critical' THEN 4
                    WHEN 'High' THEN 3
                    WHEN 'Moderate' THEN 2
                    WHEN 'Low' THEN 1
                    ELSE 0
                END
            )
                WHEN 4 THEN 'Critical'
                WHEN 3 THEN 'High'
                WHEN 2 THEN 'Moderate'
                WHEN 1 THEN 'Low'
                ELSE NULL
            END AS max_severity_level
        FROM Scan_Session s
        INNER JOIN Analysis_Results a
            ON s.session_id = a.session_id
        WHERE s.patient_id = %s
        GROUP BY s.session_id, s.session_date
        ORDER BY s.session_date ASC, s.session_id ASC
        """

        return handle_empty_df(
            self.run_query(query, (patient_id,)),
            "Risk trend was not found for this patient"
        )

    def get_session_summary(self, session_id):
        patient_query = """
        SELECT
            p.*,
            s.session_id,
            s.session_date,
            s.scan_type
        FROM Scan_Session s
        INNER JOIN Patient p
            ON s.patient_id = p.patient_id
        WHERE s.session_id = %s
        """

        summary_query = """
        SELECT
            session_id,
            MAX(risk_score) AS max_risk_score,
            CASE MAX(
                CASE severity_level
                    WHEN 'Critical' THEN 4
                    WHEN 'High' THEN 3
                    WHEN 'Moderate' THEN 2
                    WHEN 'Low' THEN 1
                    ELSE 0
                END
            )
                WHEN 4 THEN 'Critical'
                WHEN 3 THEN 'High'
                WHEN 2 THEN 'Moderate'
                WHEN 1 THEN 'Low'
                ELSE NULL
            END AS max_severity_level,
            SUM(CASE WHEN DME = 1 THEN 1 ELSE 0 END) AS dme_findings,
            SUM(CASE WHEN DR IN ('NPDR', 'PDR') THEN 1 ELSE 0 END) AS dr_findings,
            COUNT(result_id) AS analyzed_images
        FROM Analysis_Results
        WHERE session_id = %s
        GROUP BY session_id
        """

        return {
            "patient": handle_empty_df(
                self.run_query(patient_query, (session_id,)),
                "Session was not found"
            ),
            "medical_profile": self.get_medical_profile_by_session(session_id),
            "analysis_results": self.get_session_analysis_results(session_id),
            "eye_interpretation": self.get_session_eye_interpretation(
                session_id
            ),
            "clinical_summary": handle_empty_df(
                self.run_query(summary_query, (session_id,)),
                "Clinical summary was not found for this session"
            )
        }

    # Insert queries

    def insert_patient(self, patient_id, full_name=None, date_of_birth=None,
                       gender=None, phone=None, email=None):
        query = """
        INSERT INTO Patient
        (patient_id, full_name, date_of_birth, gender, phone, email)
        VALUES (%s, %s, %s, %s, %s, %s)
        """

        try:
            patient_id = str(patient_id)
            self.execute_command(query, (
                patient_id,
                full_name,
                date_of_birth,
                gender,
                phone,
                email
            ))
            return patient_id

        except mysql.connector.errors.IntegrityError as error:
            raise ValueError("Patient already exists.") from error

        except mysql.connector.errors.DatabaseError as error:
            raise RuntimeError(
                "Patient could not be inserted because of a database error."
            ) from error

    def _insert_scan_session(self, patient_id, session_date, scan_type,
                             commit=True):
        query = """
        INSERT INTO Scan_Session
        (patient_id, session_date, scan_type)
        VALUES (%s, %s, %s)
        """

        try:
            session_id = self.execute_command(
                query,
                (str(patient_id), session_date, scan_type),
                commit=commit
            )
            return session_id

        except mysql.connector.errors.IntegrityError as error:
            raise ValueError(
                "Scan session already exists or patient was not found."
            ) from error

        except mysql.connector.errors.DatabaseError as error:
            raise RuntimeError(
                "Scan session could not be inserted because of a database error."
            ) from error

    def _insert_medical_profile(self, session_id, diabetes,
                                family_history_diabetes, hypertension,
                                vision_problems, previous_eye_disease,
                                profile_date, commit=True):
        query = """
        INSERT INTO Medical_Profile
        (
            session_id,
            diabetes,
            family_history_diabetes,
            hypertension,
            vision_problems,
            previous_eye_disease,
            profile_date
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """

        try:
            profile_id = self.execute_command(
                query,
                (
                    session_id,
                    diabetes,
                    family_history_diabetes,
                    hypertension,
                    vision_problems,
                    previous_eye_disease,
                    profile_date
                ),
                commit=commit
            )
            return profile_id

        except mysql.connector.errors.IntegrityError as error:
            raise ValueError(
                "Medical profile already exists or contains an invalid reference."
            ) from error

        except mysql.connector.errors.DatabaseError as error:
            raise RuntimeError(
                "Medical profile could not be inserted because of a database error."
            ) from error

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
            session_id = self._insert_scan_session(
                patient_id,
                session_date,
                scan_type,
                commit=False
            )
            profile_id = self._insert_medical_profile(
                session_id=session_id,
                diabetes=diabetes,
                family_history_diabetes=family_history_diabetes,
                hypertension=hypertension,
                vision_problems=vision_problems,
                previous_eye_disease=previous_eye_disease,
                profile_date=session_date,
                commit=False
            )
            self.connection.commit()
            return session_id, profile_id
        except Exception:
            self.connection.rollback()
            raise

    def insert_analysis_result(self, session_id, modality, image_name, eye_side,
                               DME, DR, confidence_score=None):
        query = """
        INSERT INTO Analysis_Results
        (
            session_id,
            modality,
            image_name,
            eye_side,
            DME,
            DR,
            confidence_score,
            risk_score,
            severity_level,
            clinical_summary,
            recommendation,
            analysis_date
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, CURDATE())
        """

        result = build_analysis_result(
            session_id=session_id,
            modality=modality,
            image_name=image_name,
            eye_side=eye_side,
            dme=DME,
            dr=DR,
            confidence_score=confidence_score
        )

        try:
            result_id = self.execute_command(query, (
                result["session_id"],
                result["modality"],
                result["image_name"],
                result["eye_side"],
                result["DME"],
                result["DR"],
                result["confidence_score"],
                result["risk_score"],
                result["severity_level"],
                result["clinical_summary"],
                result["recommendation"]
            ))
            return result_id

        except mysql.connector.errors.IntegrityError as error:
            raise ValueError(
                "Analysis result contains an invalid database reference."
            ) from error

        except mysql.connector.errors.DatabaseError as error:
            raise RuntimeError(
                "Analysis result could not be inserted because of a database error."
            ) from error
