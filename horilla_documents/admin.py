from django.contrib import admin

from horilla_documents.models import Document, DocumentRequest
from horilla_documents.models import CompanyDocument

# Register your models here.
admin.site.register(Document)
admin.site.register(DocumentRequest)
admin.site.register(CompanyDocument)
