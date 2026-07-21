from rest_framework import status
from rest_framework.exceptions import APIException


class ExamCycleNotConfigured(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "No exam cycle is configured."
    default_code = "exam_cycle_not_configured"
