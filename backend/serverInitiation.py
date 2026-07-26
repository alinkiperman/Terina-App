"""Creates the database schema and loads the initial synthetic dataset."""

from pathlib import Path

from backend.csv_loader import load_csv
from backend.db_connector import DatabaseConnector
from backend.tables import (
    analysis_results,
    fundus,
    insert_table_to_sql,
    medical_profile,
    oct,
    patient,
    scan_session
)

# CSV DATA INSERTION TO SQL
BASE_DIR = Path(__file__).resolve().parents[1]
CSV_DIR = BASE_DIR / "backend" / "csv_files"
DATABASE_SCHEMA = BASE_DIR / "backend" / "database" / "tables.sql"


def initialize_database():
    db_connector = DatabaseConnector()
    fundus_df = load_csv(CSV_DIR / "EYE FUNDUS.csv")
    oct_df = load_csv(CSV_DIR / "OCT.csv")

    print("\nCSV files loaded successfully")

    db_connector.execute_sql_file(DATABASE_SCHEMA)
    connection = db_connector.connect()

    try:
        patient_table = patient(fundus_df, oct_df)
        scan_session_table = scan_session(fundus_df, oct_df)
        fundus_table = fundus(fundus_df, scan_session_table)
        oct_table = oct(oct_df, scan_session_table)
        analysis_table = analysis_results(
            fundus_df,
            oct_df,
            scan_session_table
        )
        medical_profile_table = medical_profile(
            scan_session_table,
            patient_table,
            analysis_table,
        )

        tables = [
            patient_table,
            scan_session_table,
            medical_profile_table,
            fundus_table,
            oct_table,
            analysis_table,
        ]

        for table in tables:
            insert_table_to_sql(connection, table, commit=False)

        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        db_connector.close()


if __name__ == "__main__":
    initialize_database()
