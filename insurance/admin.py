from django.contrib import admin, messages
from .models import (
    Customer,
    Agent,
    Policy,
    PolicyTransaction,
    AgentCommission,
    ServiceTicket,
)
from .services import process_policy_lifecycle


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "email", "mobile", "created_at")
    search_fields = ("name", "email", "mobile")


@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ("agent_code", "name", "agency_name", "new_business_rate", "renewal_rate")
    search_fields = ("agent_code", "name", "agency_name")


@admin.register(Policy)
class PolicyAdmin(admin.ModelAdmin):
    list_display = (
        "policy_number",
        "customer",
        "agent",
        "policy_type",
        "premium",
        "status",
        "start_date",
        "end_date",
    )
    list_filter = ("policy_type", "status", "agent")
    search_fields = ("policy_number", "customer__name", "vehicle_vin")
    actions = ["terminate_selected", "reinstate_selected", "renew_selected"]

    def save_model(self, request, obj, form, change):
        is_new = obj.pk is None
        super().save_model(request, obj, form, change)
        # Automatically create NEW_BUSINESS transaction & Agent Commission on creation
        if is_new:
            process_policy_lifecycle(
                policy=obj,
                txn_type=PolicyTransaction.TransactionType.NEW_BUSINESS,
                notes="Initial New Business policy issued via Admin.",
            )

    @admin.action(description="Terminate selected policies")
    def terminate_selected(self, request, queryset):
        for policy in queryset:
            try:
                process_policy_lifecycle(policy, PolicyTransaction.TransactionType.TERMINATION)
            except ValueError as e:
                self.message_user(request, f"{policy.policy_number}: {e}", level=messages.ERROR)

    @admin.action(description="Reinstate selected policies")
    def reinstate_selected(self, request, queryset):
        for policy in queryset:
            try:
                process_policy_lifecycle(policy, PolicyTransaction.TransactionType.REINSTATEMENT)
            except ValueError as e:
                self.message_user(request, f"{policy.policy_number}: {e}", level=messages.ERROR)

    @admin.action(description="Renew selected policies (+1 Year)")
    def renew_selected(self, request, queryset):
        for policy in queryset:
            try:
                process_policy_lifecycle(policy, PolicyTransaction.TransactionType.RENEWAL)
            except ValueError as e:
                self.message_user(request, f"{policy.policy_number}: {e}", level=messages.ERROR)


@admin.register(PolicyTransaction)
class PolicyTransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "policy", "transaction_type", "premium_delta", "created_at")
    list_filter = ("transaction_type",)
    search_fields = ("policy__policy_number",)


@admin.register(AgentCommission)
class AgentCommissionAdmin(admin.ModelAdmin):
    list_display = ("id", "agent", "transaction", "amount", "is_paid", "created_at")
    list_filter = ("is_paid", "agent")


@admin.register(ServiceTicket)
class ServiceTicketAdmin(admin.ModelAdmin):
    list_display = ("id", "subject", "customer", "policy", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("subject", "customer__name", "policy__policy_number")