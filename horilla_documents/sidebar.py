from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _

from horilla_documents.access import can_view_company_documents

MENU = _("Documents")
IMG_SRC = "images/ui/unknown_document.svg"

SUBMENUS = [
    {
        "menu": _("Company Repository"),
        "redirect": reverse_lazy("company-documents"),
        "accessibility": "horilla_documents.sidebar.repository_accessibility",
    },
]


def repository_accessibility(request, submenu, user_perms, *args, **kwargs):
    return can_view_company_documents(request.user)