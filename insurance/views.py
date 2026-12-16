import json
from django.http import HttpResponse, JsonResponse, StreamingHttpResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from .ai_service import stream_insurance_question


def dashboard(request):
    return render(request, "dashboard.html")


def create_policy_view(request):
    return HttpResponse("Create Policy view")


def policy_action_view(request, policy_id, action):
    return HttpResponse(f"Policy {policy_id} - Action: {action}")


def endorsement_view(request, policy_id):
    return HttpResponse(f"Endorsement for Policy {policy_id}")


def create_ticket_view(request):
    return HttpResponse("Create Ticket view")


def resolve_ticket_view(request, ticket_id):
    return HttpResponse(f"Resolve Ticket {ticket_id}")


def build_user_context(user) -> str:
    if not user.is_authenticated:
        return "User status: Guest (not logged in)."

    lines = [f"Logged-in username: {user.username}"]

    try:
        from .models import Policy
        policies = Policy.objects.all()[:5]
        if policies:
            lines.append("Recent Policies:")
            for p in policies:
                lines.append(f"- {p}")
    except Exception:
        pass

    try:
        from .models import Ticket
        tickets = Ticket.objects.all()[:5]
        if tickets:
            lines.append("Recent Tickets:")
            for t in tickets:
                lines.append(f"- {t}")
    except Exception:
        pass

    return "\n".join(lines)


def ai_assistant_view(request):
    return render(request, "ai_assistant.html")


@csrf_exempt
def ai_ask_api_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST method required."}, status=405)

    try:
        data = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    question = (data.get("question") or "").strip()
    if not question:
        return JsonResponse({"error": "Question cannot be empty."}, status=400)

    customer_context = build_user_context(request.user)

    try:
        return StreamingHttpResponse(
            stream_insurance_question(question, customer_context=customer_context),
            content_type="text/plain; charset=utf-8",
        )
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)