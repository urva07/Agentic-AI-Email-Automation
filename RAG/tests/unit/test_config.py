import unittest

from agentic_rag.config.settings import ApplicationSettings


class ApplicationConfigTests(unittest.TestCase):
    def test_application_settings_use_defaults(self):
        settings = ApplicationSettings.from_environment()
        self.assertIsInstance(settings.app_env, str)
        self.assertIsInstance(settings.log_level, str)
