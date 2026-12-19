import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

from agentic_rag.config import (
    application_settings,
    config,
    load_application_settings,
    load_config,
    load_environment,
)


class IngestionConfigTests(unittest.TestCase):
    def test_central_config_is_loaded_at_package_import(self):
        self.assertEqual(config.ingestion.batch_size, 10)
        self.assertIsNotNone(application_settings)

    def test_loads_bundled_config(self):
        config = load_config()
        self.assertEqual(config.ingestion.batch_size, 10)
        self.assertEqual(config.ingestion.chunking.chunk_size, 1000)
        self.assertEqual(config.connectors[0].type, "local")
        self.assertEqual(config.connectors[0].config.directory, "data")
        self.assertTrue(config.connectors[0].enabled)
        self.assertTrue(all(not source.enabled for source in config.connectors[1:]))

    def test_missing_required_connector_field_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            path.write_text(
                "ingestion:\n"
                "  batch_size: 10\n"
                "connectors:\n"
                "  - type: google_drive\n"
                "    enabled: true\n"
                "    config:\n"
                "      credentials_secret: google-secret\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValidationError):
                load_config(path)

    def test_disabled_postgres_is_still_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.yaml"
            path.write_text(
                "connectors:\n"
                "  - type: postgres\n"
                "    enabled: false\n"
                "    config:\n"
                "      host: localhost\n"
                "      database: company\n"
                "      credentials_secret: postgres-secret\n",
                encoding="utf-8",
            )
            config = load_config(path)
            self.assertFalse(config.connectors[0].enabled)

    def test_application_settings_read_environment(self):
        with patch.dict(
            os.environ,
            {
                "APP_ENV": "production",
                "DATABASE_URL": "postgresql://localhost/app",
                "LOG_LEVEL": "debug",
            },
            clear=True,
        ):
            settings = load_application_settings()
            self.assertEqual(settings.app_env, "production")
            self.assertEqual(settings.database_url, "postgresql://localhost/app")
            self.assertEqual(settings.log_level, "DEBUG")

    def test_dotenv_does_not_override_existing_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text("EXISTING=from-file\nNEW_VALUE=loaded\n", encoding="utf-8")
            with patch.dict(os.environ, {"EXISTING": "from-process"}, clear=True):
                self.assertTrue(load_environment(path))
                self.assertEqual(os.environ["EXISTING"], "from-process")
                self.assertEqual(os.environ["NEW_VALUE"], "loaded")
