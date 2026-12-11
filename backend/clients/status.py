from datetime import timedelta

from django.db.models import Q


def due_status_filters(today):
    soon = today + timedelta(days=3)
    return {
        "vencido": Q(due_date__lt=today),
        "vence_hoje": Q(due_date=today),
        "vence_breve": Q(due_date__gt=today, due_date__lte=soon),
        "em_dia": Q(due_date__gt=soon),
    }


def due_status(due_date, today):
    if due_date < today:
        return "vencido"
    if due_date == today:
        return "vence_hoje"
    if due_date <= today + timedelta(days=3):
        return "vence_breve"
    return "em_dia"
