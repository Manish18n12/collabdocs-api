import logging
import time


logger = logging.getLogger("collabdocs.requests")


class RequestLoggingMiddleware:
    """Log the HTTP method, path, status code, and duration for every request."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        started = time.perf_counter()
        status_code = 500
        try:
            response = self.get_response(request)
            status_code = response.status_code
            return response
        finally:
            elapsed_ms = (time.perf_counter() - started) * 1000
            message = f"{request.method} {request.path} {status_code} {elapsed_ms:.2f}ms"
            logger.info(message)
            print(message)
