"""Access rules for the company document repository."""


def can_view_company_documents(user):
    if not user.is_authenticated:
        return False
    if user.has_perm("horilla_documents.view_companydocument"):
        return True
    try:
        return user.employee_get is not None
    except Exception:
        return False