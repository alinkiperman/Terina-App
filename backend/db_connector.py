"""Manages the MySQL connection lifecycle and executes the database schema file."""

import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import Error


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class DatabaseConnector:
    def __init__(self, database="terina_app"):
        load_dotenv(PROJECT_ROOT / ".env")

        password = os.getenv("MYSQL_PASSWORD")
        if not password:
            raise RuntimeError(
                "MYSQL_PASSWORD is missing. Add it to the local .env file."
            )

        self.database = database
        self.config = {
            "host": os.getenv("MYSQL_HOST", "localhost"),
            "port": int(os.getenv("MYSQL_PORT", "3306")),
            "user": os.getenv("MYSQL_USER", "root"),
            "password": password,
        }
        self.connection = None

    def _connection_config(self, database):
        config = self.config.copy()
        if database:
            config["database"] = database
        return config

    def connect(self):
        if (
            self.connection is None
            or not self.connection.is_connected()
        ):
            self.connection = mysql.connector.connect(
                **self._connection_config(self.database)
            )
            print("Connected to MySQL server")

        return self.connection

    def execute_sql_file(self, file_path):
        connection = mysql.connector.connect(
            **self._connection_config(database=None)
        )
        cursor = connection.cursor()

        try:
            with open(file_path, "r", encoding="utf-8") as sql_file:
                sql_script = sql_file.read()

            commands = sql_script.split(";")

            for command in commands:
                command = command.strip()

                if not command:
                    continue

                try:
                    cursor.execute(command)

                except Error as error:
                    if error.errno not in [1007, 1050, 1826]:
                        raise

            connection.commit()
        finally:
            cursor.close()
            connection.close()

        print("SQL file executed")

    def close(self):
        if self.connection is None:
            return

        if self.connection.is_connected():
            self.connection.close()
        self.connection = None
