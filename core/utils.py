from django.utils.dateparse import parse_datetime
from rest_framework.exceptions import ValidationError


def parse_datetime_filter(value, field_name):
    parsed = parse_datetime(value)
    if parsed is None:
        raise ValidationError({field_name: "Use an ISO-8601 datetime, for example 2026-12-08T10:30:00Z."})
    return parsed
