from django.urls import path

from . import demo, views

urlpatterns = [
    path("demo/", demo.start, name="demo_start"),
    path("demo/reset/", demo.reset, name="demo_reset"),
    path("", views.home_client, name="home_client"),
    path("dashboard/", views.dashboard_client, name="dashboard_client"),
    path("login/", views.login_client, name="login_client"),
    path("create/", views.create_client, name="create_client"),
    path("logout/", views.logout_client, name="logout_client"),
    path("clients/", views.list_clients, name="list_clients"),
    path("clients/cadastro/", views.cadastro_client, name="cadastro_client"),
    path("clients/update/<int:client_id>/", views.update_client, name="update_client"),
    path("clients/delete/<int:client_id>/", views.delete_client, name="delete_client"),
    path("config/", views.config_client, name="config_client"),
]
