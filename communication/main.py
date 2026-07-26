"""Creates and connects all application-layer objects, then starts the GUI."""

from backend.db_connector import DatabaseConnector
from backend.patient_model import PatientModel
from backend.scan_model import ScanModel

from communication.api import AppAPI
from communication.application_state import ApplicationState
from communication.patient_controller import PatientController
from communication.query import DataQueries
from communication.scan_controller import ScanController

from frontend.app import App


def build_application():
    db_connector = DatabaseConnector()

    try:
        connection = db_connector.connect()
        queries = DataQueries(connection)

        patient_model = PatientModel()
        scan_model = ScanModel()
        state = ApplicationState()

        patient_controller = PatientController(
            patient_model,
            queries,
            state
        )
        scan_controller = ScanController(
            scan_model,
            queries,
            state
        )

        api = AppAPI(
            patient_controller,
            scan_controller,
            state
        )
        app = App(api)
    except Exception:
        db_connector.close()
        raise

    return app, api, db_connector


def main():
    app, api, db_connector = build_application()

    try:
        app.mainloop()
    finally:
        api.clear_state()
        db_connector.close()


if __name__ == "__main__":
    main()
