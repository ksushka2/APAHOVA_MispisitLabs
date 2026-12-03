from django.urls import path
from django.contrib.auth import views as auth_views
from core.forms import LoginForm

from core.views import (
    access_denied,
    dashboard,
    home,
    notification_list,
    request_create,
    request_detail,
    request_list,
    register,
    request_review,
    health,
)

urlpatterns = [
    path("health/", health, name="health"),
    path("accounts/register/", register, name="register"),
    path("accounts/login/", auth_views.LoginView.as_view(
        template_name="core/login.html", authentication_form=LoginForm,
        extra_context={"version": "0.0.7", "active_nav": "login"},
    ), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", home, name="home"),
    path("dashboard/", dashboard, name="dashboard"),
    path("requests/", request_list, name="request_list"),
    path("requests/new/", request_create, name="request_create"),
    path("requests/<int:pk>/", request_detail, name="request_detail"),
    path("requests/<int:pk>/review/", request_review, name="request_review"),
    path("access-denied/", access_denied, name="access_denied"),
    path("notifications/", notification_list, name="notification_list"),
]
