from functools import wraps

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ProjectForm
from .models import Project


def ajax_login_required(view):
    """Для fetch-запросов: вместо редиректа на вход отдаём json с 401."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse(
                {"status": "error", "message": "Войдите или зарегистрируйтесь"}, status=401
            )
        return view(request, *args, **kwargs)
    return wrapper


def paginate(request, queryset):
    return Paginator(queryset, settings.PROJECTS_PER_PAGE).get_page(request.GET.get("page"))


def project_list(request):
    projects = Project.objects.select_related("owner").order_by("-created_at")
    return render(request, "projects/project_list.html", {
        "projects": projects,
        "page_obj": paginate(request, projects),
        "query_prefix": "",
    })


@login_required
def favorites(request):
    projects = request.user.favorites.select_related("owner").order_by("-created_at")
    return render(request, "projects/favorite_projects.html", {"projects": projects})


def project_detail(request, project_id):
    project = get_object_or_404(Project.objects.select_related("owner"), pk=project_id)
    return render(request, "projects/project-details.html", {"project": project})


@login_required
def create_project(request):
    form = ProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        project.participants.add(request.user)
        return redirect("projects:detail", project_id=project.id)
    return render(request, "projects/create-project.html", {"form": form, "is_edit": False})


@login_required
def edit_project(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner != request.user:
        return HttpResponseForbidden("Редактировать проект может только автор")
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("projects:detail", project_id=project.id)
    return render(request, "projects/create-project.html", {"form": form, "is_edit": True})


@require_POST
@ajax_login_required
def complete_project(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner != request.user:
        return JsonResponse({"status": "error", "message": "Только автор"}, status=403)
    if project.status != Project.OPEN:
        return JsonResponse({"status": "error", "message": "Проект уже закрыт"}, status=400)
    project.status = Project.CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": Project.CLOSED})


@require_POST
@ajax_login_required
def toggle_participate(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner == request.user:
        return JsonResponse({"status": "error", "message": "Автор уже в проекте"}, status=400)
    if project.participants.filter(pk=request.user.pk).exists():
        project.participants.remove(request.user)
        participant = False
    else:
        project.participants.add(request.user)
        participant = True
    return JsonResponse({"status": "ok", "participant": participant})


@require_POST
@ajax_login_required
def toggle_favorite(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if request.user.favorites.filter(pk=project.pk).exists():
        request.user.favorites.remove(project)
        favorited = False
    else:
        request.user.favorites.add(project)
        favorited = True
    return JsonResponse({"status": "ok", "favorited": favorited})
