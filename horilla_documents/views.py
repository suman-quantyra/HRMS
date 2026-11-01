import os

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.utils.translation import gettext as _

from base.auth_backends import resolve_company_id_for_new_record
from base.models import Company
from horilla.horilla_middlewares import get_selected_company
from horilla_documents.access import can_view_company_documents
from horilla_documents.forms import CompanyDocumentForm
from horilla_documents.models import COMPANY_DOCUMENT_CATEGORIES, CompanyDocument


def _require_repository_access(request):
	if not can_view_company_documents(request.user):
		raise PermissionDenied


def _require_model_permission(request, action):
	if not request.user.has_perm(f"horilla_documents.{action}_companydocument"):
		raise PermissionDenied


def _company_for_new_document(request):
	company_id = resolve_company_id_for_new_record(request)
	if company_id is None:
		try:
			company_id = request.user.employee_get.get_company().pk
		except Exception as exc:
			raise PermissionDenied from exc

	allowed_company_ids = getattr(request, "allowed_company_ids", None)
	if allowed_company_ids is not None and company_id not in allowed_company_ids:
		raise PermissionDenied

	return get_object_or_404(Company, pk=company_id)


@login_required
def company_documents(request):
	_require_repository_access(request)
	upload_form = CompanyDocumentForm()

	if request.method == "POST":
		_require_model_permission(request, "add")
		upload_form = CompanyDocumentForm(request.POST, request.FILES)
		if upload_form.is_valid():
			document = upload_form.save(commit=False)
			document.company = _company_for_new_document(request)
			document.original_filename = os.path.basename(
				request.FILES["file"].name
			)
			document.save()
			messages.success(request, _("Company document uploaded."))
			return redirect("company-documents")

	documents = CompanyDocument.objects.select_related("company", "created_by")
	category = request.GET.get("category", "")
	query = request.GET.get("q", "").strip()
	category_values = {value for value, _label in COMPANY_DOCUMENT_CATEGORIES}
	if category in category_values:
		documents = documents.filter(category=category)
	if query:
		documents = documents.filter(
			Q(title__icontains=query)
			| Q(description__icontains=query)
			| Q(original_filename__icontains=query)
		)
	has_documents = documents.exists()

	document_groups = [
		{
			"value": value,
			"label": label,
			"documents": documents.filter(category=value),
		}
		for value, label in COMPANY_DOCUMENT_CATEGORIES
	]
	selected_company = get_selected_company()
	company_name = None
	if selected_company not in (None, "all"):
		company_name = Company.objects.filter(pk=selected_company).values_list(
			"company", flat=True
		).first()

	return render(
		request,
		"horilla_documents/company_repository.html",
		{
			"document_groups": document_groups,
			"has_documents": has_documents,
			"category_choices": COMPANY_DOCUMENT_CATEGORIES,
			"selected_category": category,
			"search_query": query,
			"upload_form": upload_form,
			"can_upload": request.user.has_perm(
				"horilla_documents.add_companydocument"
			),
			"can_change": request.user.has_perm(
				"horilla_documents.change_companydocument"
			),
			"can_delete": request.user.has_perm(
				"horilla_documents.delete_companydocument"
			),
			"company_name": company_name,
		},
	)


@login_required
def company_document_download(request, pk):
	_require_repository_access(request)
	document = get_object_or_404(CompanyDocument.objects, pk=pk)
	response = FileResponse(
		document.file.open("rb"),
		as_attachment=True,
		filename=document.original_filename or os.path.basename(document.file.name),
	)
	response["X-Content-Type-Options"] = "nosniff"
	response["Cache-Control"] = "private, no-store"
	return response


@login_required
def company_document_edit(request, pk):
	_require_repository_access(request)
	_require_model_permission(request, "change")
	document = get_object_or_404(CompanyDocument.objects, pk=pk)
	form = CompanyDocumentForm(request.POST or None, request.FILES or None, instance=document)
	if request.method == "POST" and form.is_valid():
		updated = form.save(commit=False)
		if request.FILES.get("file"):
			updated.original_filename = os.path.basename(request.FILES["file"].name)
		updated.save()
		messages.success(request, _("Company document updated."))
		return redirect("company-documents")
	return render(
		request,
		"horilla_documents/company_document_form.html",
		{"form": form, "document": document},
	)


@login_required
@require_POST
def company_document_delete(request, pk):
	_require_repository_access(request)
	_require_model_permission(request, "delete")
	document = get_object_or_404(CompanyDocument.objects, pk=pk)
	document.delete()
	messages.success(request, _("Company document deleted."))
	return redirect("company-documents")
