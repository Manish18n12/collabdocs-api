from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


def _flatten_error(detail):
    if isinstance(detail, dict):
        return "; ".join(f"{key}: {_flatten_error(value)}" for key, value in detail.items())
    if isinstance(detail, (list, tuple)):
        return "; ".join(_flatten_error(value) for value in detail)
    return str(detail)


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    if response.status_code in {400, 404, 409}:
        detail = response.data.get("detail", response.data) if isinstance(response.data, dict) else response.data
        response.data = {"error": _flatten_error(detail) or "Request failed."}
    return response


def conflict_response(message):
    return Response({"error": message}, status=status.HTTP_409_CONFLICT)
