# Terina App

Terina App is an educational biomedical engineering project for managing and reviewing medical imaging data.

The system provides a MySQL database, backend logic, an internal AppAPI communication layer, and a user interface for managing patients, medical profiles, scan sessions, and analysis results.

Patient information is synthetic, and the project is intended solely as a clinical decision-support infrastructure prototype developed as part of a Health Information Systems course.

## Architecture

- `backend/db_connector.py` defines the database connector class.
- `backend/patient_model.py` and `backend/scan_model.py` hold the patient and scan records currently loaded by the application.
- `backend/random_data.py`, `backend/clinical_profile_generator.py`, and `backend/tables.py` build the synthetic records used to initialize the educational database.
- `communication/query.py` is the database retrieval and insertion gateway.
- `communication/patient_controller.py` and `communication/scan_controller.py` coordinate application operations without containing SQL or GUI code.
- `communication/application_state.py` stores only the active patient and scan model instances.
- `communication/api.py` is the public interface used by the frontend.
- `communication/main.py` creates and connects the backend, communication, and frontend object instances and starts the application.
- `frontend/app.py` and `frontend/views.py` contain the desktop user interface classes and components.

Every scan session is created in the same transaction as exactly one medical profile.

## Dataset

[OCT and Eye Fundus Dataset](https://github.com/Traslational-Visual-Health-Laboratory/OCT-AND-EYE-FUNDUS-DATASET)

The dataset is used for educational and research purposes. All imaging data and medical labels belong to the original dataset authors.

This project is not intended for real-world clinical diagnosis or treatment decisions.

## Author

Alin Kiperman  
B.Sc. Biomedical Engineering Student
