"""Offline adapter failure-boundary checks; real SQL acceptance is in verify_postgres_lab."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
import unittest
from unittest.mock import MagicMock, patch

from securecloud.persistence import Database


class DriverError(Exception):
    pass


class PostgresTimeoutBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.connection = MagicMock()
        self.connection.__enter__.return_value = self.connection
        self.driver = ModuleType("psycopg")
        self.driver.Error = DriverError
        self.driver.connect = MagicMock(return_value=self.connection)
        rows = ModuleType("psycopg.rows")
        rows.dict_row = object()
        self.modules = patch.dict("sys.modules", {"psycopg": self.driver, "psycopg.rows": rows})
        self.modules.start()
        self.addCleanup(self.modules.stop)
        self.database = Database(Path("unused.sqlite"), "postgresql://generated@localhost/generated", True)

    def test_limits_are_active_before_first_application_statement(self):
        observed = []
        self.connection.execute.side_effect = lambda statement, *args: observed.append(statement) or MagicMock()
        with self.database.connect() as connection:
            connection.execute("BEGIN")
            connection.execute("SELECT 1")
        self.assertEqual(observed, [
            "SET LOCAL statement_timeout = '5000ms'",
            "SET LOCAL lock_timeout = '2000ms'",
            "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ",
            "SELECT 1",
        ])
        self.assertEqual(self.driver.connect.call_args.kwargs["connect_timeout"], 5)
        self.assertIsNone(self.connection.__exit__.call_args.args[0])

    def test_failed_limit_setup_never_exposes_connection(self):
        self.connection.execute.side_effect = DriverError("PRIVATE-DSN-OR-SERVER-TEXT")
        reached = False
        with self.assertRaisesRegex(RuntimeError, "^PostgreSQL operation failed; inspect private database diagnostics$"):
            with self.database.connect():
                reached = True
        self.assertFalse(reached)
        self.assertIs(self.connection.__exit__.call_args.args[0], DriverError)

    def test_application_driver_failure_reaches_transaction_exit_and_is_sanitized(self):
        with self.assertRaises(RuntimeError) as captured:
            with self.database.connect():
                raise DriverError("PRIVATE-SQL-AND-VALUES")
        self.assertNotIn("PRIVATE", str(captured.exception))
        self.assertTrue(captured.exception.__suppress_context__)
        self.assertIs(self.connection.__exit__.call_args.args[0], DriverError)

    def test_connection_failure_is_sanitized(self):
        self.driver.connect.side_effect = DriverError("PRIVATE-CONNECTION-DETAILS")
        with self.assertRaisesRegex(RuntimeError, "^PostgreSQL operation failed; inspect private database diagnostics$"):
            with self.database.connect():
                self.fail("Failed connection must not be yielded")

    def test_business_exception_is_preserved_for_caller(self):
        with self.assertRaisesRegex(ValueError, "generated business rejection"):
            with self.database.connect():
                raise ValueError("generated business rejection")
        self.assertIs(self.connection.__exit__.call_args.args[0], ValueError)

    def test_sqlite_path_does_not_import_or_connect_postgres(self):
        with TemporaryDirectory() as directory:
            database = Database(Path(directory) / "fixture.sqlite")
            with database.connect() as connection:
                connection.execute("CREATE TABLE generated(value INTEGER)")
                connection.execute("INSERT INTO generated VALUES (1)")
            with database.connect() as connection:
                self.assertEqual(connection.execute("SELECT value FROM generated").fetchone()[0], 1)
        self.driver.connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
