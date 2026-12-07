"""
System-wide enumerations for tenant types and user roles.

These live in ``common`` so that both the data-access layer
(``common.permissions``) and the identity app (``accounts``) can import
them without creating a circular dependency.

The role set implements the nine-role model defined in SRS §3.4.1, grouped
by the type of tenant (subscribing organisation) the role belongs to.
"""
from django.db import models


class TenantType(models.TextChoices):
    """The category of a subscribing organisation (SRS §1.1, §3.4.1)."""

    CLIENT = "client", "Client (Owner)"
    CONTRACTOR = "contractor", "Contractor"
    CONSULTANT = "consultant", "Consultant"


class Role(models.TextChoices):
    """The nine WCPMS user roles (SRS §3.4.1)."""

    # Global / platform
    SUPER_ADMIN = "super_admin", "Super Admin"

    # Client tenant
    CLIENT_ADMIN = "client_admin", "Client Admin"
    PROCUREMENT_MANAGER = "procurement_manager", "Procurement / Bid Manager"
    FINANCE_CONTROLLER = "finance_controller", "Budget / Finance Controller"
    CLIENT_VIEWER = "client_viewer", "Client (View-only)"

    # Contractor tenant
    CONTRACTOR_ADMIN = "contractor_admin", "Contractor Admin"
    CONTRACTOR_PM = "contractor_pm", "Contractor Project Manager"
    SITE_ENGINEER = "site_engineer", "Site Engineer"

    # Consultant tenant
    CONSULTANT = "consultant", "Consultant / Quality Controller"


# Roles grouped by the tenant type they may belong to. Used when validating
# that a user's role is consistent with their tenant (accounts.User.clean).
CLIENT_ROLES = frozenset(
    {
        Role.CLIENT_ADMIN,
        Role.PROCUREMENT_MANAGER,
        Role.FINANCE_CONTROLLER,
        Role.CLIENT_VIEWER,
    }
)
CONTRACTOR_ROLES = frozenset(
    {
        Role.CONTRACTOR_ADMIN,
        Role.CONTRACTOR_PM,
        Role.SITE_ENGINEER,
    }
)
CONSULTANT_ROLES = frozenset({Role.CONSULTANT})

# Roles that administer their own tenant's users/subscription.
TENANT_ADMIN_ROLES = frozenset(
    {Role.CLIENT_ADMIN, Role.CONTRACTOR_ADMIN, Role.CONSULTANT}
)

# Read-only roles: may never perform an unsafe (write) HTTP method anywhere in
# the API. Enforced globally by ``permissions.ReadOnlyRoleGuard``.
READ_ONLY_ROLES = frozenset({Role.CLIENT_VIEWER})

# --- Sub-user creation matrix ---------------------------------------------
# Which roles a *tenant admin* may hand out when inviting a sub-user
# (``POST /api/v1/tenant/users/``). This is deliberately NARROWER than
# ``roles_for_tenant_type``: an admin may not mint another administrator, so
# CLIENT_ADMIN / CONTRACTOR_ADMIN are absent from the creatable sets. The
# Consultant tenant has a single role, which doubles as its admin, so a
# Consultant Admin may only ever create more Consultant / Quality Controllers.
CREATABLE_SUBUSER_ROLES = {
    TenantType.CLIENT: frozenset(
        {
            Role.PROCUREMENT_MANAGER,
            Role.FINANCE_CONTROLLER,
            Role.CLIENT_VIEWER,
        }
    ),
    TenantType.CONTRACTOR: frozenset(
        {
            Role.CONTRACTOR_PM,
            Role.SITE_ENGINEER,
        }
    ),
    TenantType.CONSULTANT: frozenset({Role.CONSULTANT}),
}


def roles_for_tenant_type(tenant_type: str) -> frozenset:
    """Return the set of roles valid for a given tenant type."""
    return {
        TenantType.CLIENT: CLIENT_ROLES,
        TenantType.CONTRACTOR: CONTRACTOR_ROLES,
        TenantType.CONSULTANT: CONSULTANT_ROLES,
    }.get(tenant_type, frozenset())


def creatable_subuser_roles(tenant_type: str) -> frozenset:
    """Return the roles a tenant admin of ``tenant_type`` may assign.

    Used by both the serializer validation and the ``assignable-roles``
    endpoint that drives the SPA's "Add Member" dropdown, so the API and the
    UI can never disagree about what is allowed.
    """
    return CREATABLE_SUBUSER_ROLES.get(tenant_type, frozenset())
