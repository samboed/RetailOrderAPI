from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError


class InvalidTokenError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Invalid or expired confirmation link.'
    default_code = 'invalid_confirmation_link'


class PasswordValidationError(ValidationError):
    default_code = 'password_validation_error'
