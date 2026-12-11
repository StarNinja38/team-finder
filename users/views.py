from django.conf import settings
from django.contrib.auth import get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ChangePasswordForm, EditProfileForm, LoginForm, RegisterForm

User = get_user_model()

# фильтры страницы участников (вариант 1)
FILTERS = {
    "owners-of-favorite-projects": lambda me: User.objects.filter(
        owned_projects__interested_users=me
    ),
    "owners-of-participating-projects": lambda me: User.objects.filter(
        owned_projects__participants=me
    ).exclude(pk=me.pk),
    "interested-in-my-projects": lambda me: User.objects.filter(favorites__owner=me),
    "participants-of-my-projects": lambda me: User.objects.filter(
        participated_projects__owner=me
    ).exclude(pk=me.pk),
}


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("users:login")
    return render(request, "users/register.html", {"form": form})


def login_view(request):
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.user)
        return redirect("projects:list")
    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("projects:list")


def user_detail(request, user_id):
    profile = get_object_or_404(User, pk=user_id)
    return render(request, "users/user-details.html", {"user": profile})


@login_required
def edit_profile(request):
    form = EditProfileForm(
        request.POST or None, request.FILES or None, instance=request.user
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("users:detail", user_id=request.user.id)
    return render(request, "users/edit_profile.html", {"form": form})


@login_required
def change_password(request):
    form = ChangePasswordForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        return redirect("users:detail", user_id=user.id)
    return render(request, "users/change_password.html", {"form": form})


def users_list(request):
    users = User.objects.filter(is_active=True)
    active_filter = request.GET.get("filter", "")
    query_prefix = ""
    if request.user.is_authenticated and active_filter in FILTERS:
        users = FILTERS[active_filter](request.user).filter(is_active=True).distinct()
        query_prefix = f"filter={active_filter}&"
    else:
        active_filter = ""
    users = users.order_by("-id")
    page_obj = Paginator(users, settings.USERS_PER_PAGE).get_page(request.GET.get("page"))
    return render(request, "users/participants.html", {
        "participants": users,
        "page_obj": page_obj,
        "active_filter": active_filter,
        "query_prefix": query_prefix,
    })
