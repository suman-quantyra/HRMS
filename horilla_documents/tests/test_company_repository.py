from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import Http404
from django.test import RequestFactory, TestCase
from django.urls import reverse

from horilla.testkit import CompanyFilterTestMixin, make_company, make_employee, make_user
from horilla_documents.access import can_view_company_documents
from horilla_documents.forms import CompanyDocumentForm
from horilla_documents.models import CompanyDocument
from horilla_documents.views import company_document_download


class CompanyDocumentRepositoryTests(CompanyFilterTestMixin, TestCase):
    def setUp(self):
        self.company_a = make_company("Repository A")
        self.company_b = make_company("Repository B", hq=False)
        self.employee = make_employee(
            company=self.company_a, email="reader@repository-a.example"
        )
        self.document_a = CompanyDocument._base_manager.create(
            company=self.company_a,
            title="Leave Policy",
            category="leave_policy",
            file=SimpleUploadedFile("leave-policy.pdf", b"%PDF-1.4 policy"),
        )
        self.document_b = CompanyDocument._base_manager.create(
            company=self.company_b,
            title="Holiday Calendar",
            category="holiday_calendar",
            file=SimpleUploadedFile("holiday-calendar.pdf", b"%PDF-1.4 calendar"),
        )

    def test_company_manager_limits_repository_to_selected_company(self):
        self.set_company_context(self.company_a.pk)

        self.assertEqual(list(CompanyDocument.objects.all()), [self.document_a])

    def test_employee_can_view_company_repository(self):
        self.assertTrue(can_view_company_documents(self.employee.employee_user_id))

    def test_unrelated_user_needs_explicit_view_permission(self):
        user = make_user("outside-reader")
        self.assertFalse(can_view_company_documents(user))

        permission = Permission.objects.get(codename="view_companydocument")
        user.user_permissions.add(permission)
        user = type(user).objects.get(pk=user.pk)
        self.assertTrue(can_view_company_documents(user))

    def test_form_does_not_accept_company_from_client(self):
        self.assertNotIn("company", CompanyDocumentForm().fields)

    def test_executable_upload_is_rejected(self):
        document = CompanyDocument(
            company=self.company_a,
            title="Unsafe file",
            category="other",
            file=SimpleUploadedFile("payload.html", b"<script>alert(1)</script>"),
        )

        with self.assertRaises(ValidationError):
            document.full_clean()

    def test_employee_downloads_company_file_as_attachment(self):
        self.set_company_context(self.company_a.pk)
        request = RequestFactory().get("/")
        request.user = self.employee.employee_user_id

        response = company_document_download(request, self.document_a.pk)

        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertEqual(response["Cache-Control"], "private, no-store")
        self.assertEqual(b"".join(response.streaming_content), b"%PDF-1.4 policy")

    def test_download_cannot_cross_selected_company(self):
        self.set_company_context(self.company_b.pk)
        request = RequestFactory().get("/")
        request.user = self.employee.employee_user_id

        with self.assertRaises(Http404):
            company_document_download(request, self.document_a.pk)

    def test_non_employee_without_permission_cannot_download(self):
        self.set_company_context(self.company_a.pk)
        request = RequestFactory().get("/")
        request.user = make_user("outside-downloader")

        with self.assertRaises(PermissionDenied):
            company_document_download(request, self.document_a.pk)

    def test_repository_page_shows_only_the_active_company_documents(self):
        user = self.employee.employee_user_id
        user.is_new_employee = False
        user.save(update_fields=["is_new_employee"])
        self.client.force_login(user)
        session = self.client.session
        session["selected_company"] = str(self.company_a.pk)
        session.save()

        response = self.client.get(reverse("company-documents"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Leave Policy")
        self.assertNotContains(response, "holiday-calendar.pdf")