from django.db import transaction
from django.http import JsonResponse
from django.urls import include, path
from django.utils import timezone
from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema
from drf_spectacular.views import SpectacularAPIView
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.accounts.models import User
from apps.budget.models import BudgetPlan, Expense
from apps.budget.serializers import BudgetPlanSerializer, ExpenseSerializer
from apps.budget.services import record_expense
from apps.common.enums import Role
from apps.materials.models import Material, MaterialMovement
from apps.materials.serializers import MaterialMovementSerializer, MaterialSerializer
from apps.materials.services import record_movement
from apps.projects.models import Project, ProgressUpdate
from apps.projects.serializers import ProgressUpdateSerializer, ProjectSerializer
from apps.projects.services import record_progress, visible_projects_for


class WorkflowPermission(BasePermission):
    def has_permission(self, request, view):
        allowed = view.write_roles.get(view.action)
        return request.user.is_authenticated and (allowed is None or request.user.role in allowed)


class WorkflowViewSet(viewsets.GenericViewSet):
    permission_classes = [WorkflowPermission]
    write_roles = {}


class ProjectViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, WorkflowViewSet):
    queryset = Project.all_objects.none()
    serializer_class = ProjectSerializer
    write_roles = {"record_progress": {Role.SITE_ENGINEER}}

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        return visible_projects_for(self.request.user)

    @extend_schema(request=ProgressUpdateSerializer, responses={201: ProgressUpdateSerializer})
    @action(detail=True, methods=["post"], url_path="record-progress")
    def record_progress(self, request, pk=None):
        project = self.get_object()
        payload = {**request.data, "project": project.pk}
        payload.setdefault("report_date", timezone.localdate())
        serializer = self.get_serializer_for_report(payload)
        report = record_progress(
            project=project,
            user=request.user,
            percent_complete=serializer.validated_data["percent_complete"],
            report_date=serializer.validated_data["report_date"],
            narrative=serializer.validated_data.get("narrative", ""),
        )
        return Response(ProgressUpdateSerializer(report).data, status=status.HTTP_201_CREATED)

    def get_serializer_for_report(self, payload):
        serializer = ProgressUpdateSerializer(data=payload, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        return serializer


def report_projects(request):
    if request is None or not request.user.is_authenticated:
        return Project.all_objects.none()
    return visible_projects_for(request.user)


class ProgressFilter(filters.FilterSet):
    project = filters.ModelChoiceFilter(queryset=report_projects)

    class Meta:
        model = ProgressUpdate
        fields = ["project"]


class ProgressViewSet(mixins.ListModelMixin, WorkflowViewSet):
    queryset = ProgressUpdate.all_objects.none()
    serializer_class = ProgressUpdateSerializer
    filterset_class = ProgressFilter

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        return ProgressUpdate.all_objects.filter(project__in=visible_projects_for(self.request.user)).order_by(
            "-report_date", "-pk"
        )


MATERIAL_ROLES = {Role.CONTRACTOR_ADMIN, Role.CONTRACTOR_PM, Role.SITE_ENGINEER}
BUDGET_ROLES = {Role.CLIENT_ADMIN, Role.FINANCE_CONTROLLER, Role.CONTRACTOR_ADMIN, Role.CONTRACTOR_PM}


class MaterialViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, WorkflowViewSet):
    serializer_class = MaterialSerializer
    write_roles = {"create": MATERIAL_ROLES}

    def get_queryset(self):
        return Material.objects.order_by("name", "pk")


class MovementViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, WorkflowViewSet):
    serializer_class = MaterialMovementSerializer
    write_roles = {"create": MATERIAL_ROLES}

    def get_queryset(self):
        return MaterialMovement.objects.select_related("material", "project", "recorded_by").order_by("-created_at", "-pk")

    def perform_create(self, serializer):
        serializer.instance = record_movement(user=self.request.user, **serializer.validated_data)


class BudgetPlanViewSet(mixins.ListModelMixin, WorkflowViewSet):
    serializer_class = BudgetPlanSerializer
    filterset_fields = ["project"]
    write_roles = {"approve": BUDGET_ROLES}

    def get_queryset(self):
        return BudgetPlan.objects.select_related("project").prefetch_related("categories").order_by("pk")

    @extend_schema(request=None, responses=BudgetPlanSerializer)
    @action(detail=True, methods=["post"])
    @transaction.atomic
    def approve(self, request, pk=None):
        plan = self.get_queryset().select_for_update().get(pk=self.get_object().pk)
        plan.is_approved = True
        plan.approved_by = request.user
        plan.approved_at = timezone.now()
        plan.save()
        return Response(self.get_serializer(plan).data)


class ExpenseViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, WorkflowViewSet):
    serializer_class = ExpenseSerializer
    filterset_fields = ["project"]
    write_roles = {"create": BUDGET_ROLES | {Role.SITE_ENGINEER}}

    def get_queryset(self):
        return Expense.objects.select_related("project", "category", "recorded_by").order_by("-expense_date", "-pk")

    def perform_create(self, serializer):
        serializer.instance = record_expense(user=self.request.user, **serializer.validated_data)


class CurrentUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("email", "full_name", "role", "tenant")


@extend_schema(responses=CurrentUserSerializer)
@api_view(["GET"])
def current_user(request):
    return Response(CurrentUserSerializer(request.user).data)


router = SimpleRouter()
router.register("projects/progress", ProgressViewSet, basename="progress")
router.register("projects", ProjectViewSet, basename="project")
router.register("materials/movements", MovementViewSet, basename="movement")
router.register("materials", MaterialViewSet, basename="material")
router.register("budget/plans", BudgetPlanViewSet, basename="budget-plan")
router.register("budget/expenses", ExpenseViewSet, basename="expense")

urlpatterns = [
    path("api/health/", lambda request: JsonResponse({"status": "ok"})),
    path("api/v1/auth/login/", TokenObtainPairView.as_view(), name="login"),
    path("api/v1/auth/me/", current_user, name="current-user"),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/", include(router.urls)),
]
