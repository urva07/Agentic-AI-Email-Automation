import unittest

from Generation.errors.appError import AppError
from Generation.errors.validationError import InputValidationError


class InputValidationErrorTests(unittest.TestCase):
    def test_error_preserves_validation_message(self):
        with self.assertRaises(AppError) as raised:
            raise InputValidationError("Email address is required")

        error = raised.exception
        self.assertIsInstance(error, ValueError)
        self.assertEqual(error.message, "Email address is required")
        self.assertEqual(str(error), "Email address is required")
        self.assertEqual(error.status_code, 400)

    def test_base_error_uses_supplied_status_code(self):
        error = AppError("Service unavailable", 503)

        self.assertEqual(error.message, "Service unavailable")
        self.assertEqual(str(error), "Service unavailable")
        self.assertEqual(error.status_code, 503)
