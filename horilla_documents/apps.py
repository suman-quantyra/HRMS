from django.apps import AppConfig
from django.conf import settings
from django.urls import include, path
from django.utils.translation import gettext_lazy as _


class HorillaDoumentsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "horilla_documents"
    verbose_name = _("Documents")

    def ready(self):
        from horilla.urls import urlpatterns

        urlpatterns.append(
            path("company-documents/", include("horilla_documents.urls"))
        )
        settings.APP_URLS.append("horilla_documents.urls")
