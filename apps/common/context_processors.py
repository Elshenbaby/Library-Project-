from apps.circulation.constants import LOAN_PERIOD_DAYS, MAX_OUTSTANDING_COPIES


def library_rules(request):
    return {"LOAN_PERIOD_DAYS": LOAN_PERIOD_DAYS, "MAX_OUTSTANDING_COPIES": MAX_OUTSTANDING_COPIES}
