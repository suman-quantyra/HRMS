from django.urls import path

from horilla_documents import views

urlpatterns = [
    path("", views.company_documents, name="company-documents"),
    path("<int:pk>/download/", views.company_document_download, name="company-document-download"),
    path("<int:pk>/edit/", views.company_document_edit, name="company-document-edit"),
    path("<int:pk>/delete/", views.company_document_delete, name="company-document-delete"),
]