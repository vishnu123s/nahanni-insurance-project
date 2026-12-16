from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("policy/create/", views.create_policy_view, name="create_policy"),
    path("policy/<int:policy_id>/<str:action>/", views.policy_action_view, name="policy_action"),
    path("policy/<int:policy_id>/endorse/", views.endorsement_view, name="endorsement"),
    path("ticket/create/", views.create_ticket_view, name="create_ticket"),
    path("ticket/<int:ticket_id>/resolve/", views.resolve_ticket_view, name="resolve_ticket"),
    # AI Assistant routes
    path("ai-assistant/", views.ai_assistant_view, name="ai_assistant"),
    path("api/ai-ask/", views.ai_ask_api_view, name="ai_ask_api"),
]