// Role + tenant-type constants mirroring the backend (apps/common/enums.py).
export const ROLES = {
  SUPER_ADMIN: "super_admin",
  CLIENT_ADMIN: "client_admin",
  PROCUREMENT_MANAGER: "procurement_manager",
  FINANCE_CONTROLLER: "finance_controller",
  CLIENT_VIEWER: "client_viewer",
  CONTRACTOR_ADMIN: "contractor_admin",
  CONTRACTOR_PM: "contractor_pm",
  SITE_ENGINEER: "site_engineer",
  CONSULTANT: "consultant",
};

export const ROLE_LABELS = {
  super_admin: "Super Admin",
  client_admin: "Client Admin",
  procurement_manager: "Procurement / Bid Manager",
  finance_controller: "Budget / Finance Controller",
  client_viewer: "Client (View-only)",
  contractor_admin: "Contractor Admin",
  contractor_pm: "Contractor Project Manager",
  site_engineer: "Site Engineer",
  consultant: "Consultant / Quality Controller",
};

export const TENANT_TYPES = {
  CLIENT: "client",
  CONTRACTOR: "contractor",
  CONSULTANT: "consultant",
};

export const CLIENT_ROLES = [
  ROLES.CLIENT_ADMIN,
  ROLES.PROCUREMENT_MANAGER,
  ROLES.FINANCE_CONTROLLER,
  ROLES.CLIENT_VIEWER,
];

// Roles that administer their own tenant (mirrors TENANT_ADMIN_ROLES).
export const TENANT_ADMIN_ROLES = [
  ROLES.CLIENT_ADMIN,
  ROLES.CONTRACTOR_ADMIN,
  ROLES.CONSULTANT,
];

// Roles with strictly read-only access anywhere in the app (READ_ONLY_ROLES).
export const READ_ONLY_ROLES = [ROLES.CLIENT_VIEWER];

// Which roles a tenant admin may assign when inviting a sub-user — mirrors
// CREATABLE_SUBUSER_ROLES in apps/common/enums.py. Deliberately excludes the
// admin roles themselves: an admin cannot mint another administrator.
//
// The "Add Member" form prefers the live list from
// GET /tenant/users/assignable-roles/ and falls back to this table offline, so
// the two must be changed together.
export const CREATABLE_SUBUSER_ROLES = {
  [TENANT_TYPES.CLIENT]: [
    ROLES.PROCUREMENT_MANAGER,
    ROLES.FINANCE_CONTROLLER,
    ROLES.CLIENT_VIEWER,
  ],
  [TENANT_TYPES.CONTRACTOR]: [ROLES.CONTRACTOR_PM, ROLES.SITE_ENGINEER],
  [TENANT_TYPES.CONSULTANT]: [ROLES.CONSULTANT],
};

/** Roles the given admin may assign, derived from their tenant type. */
export function creatableSubuserRoles(tenantType) {
  return CREATABLE_SUBUSER_ROLES[tenantType] || [];
}

export function hasRole(user, roles) {
  if (!user) return false;
  if (user.role === ROLES.SUPER_ADMIN) return true;
  return roles.includes(user.role);
}

/** True when the user may invite/manage members of their organisation. */
export function isTenantAdmin(user) {
  return hasRole(user, TENANT_ADMIN_ROLES);
}

/** True when the user's role can never write (Client View-only). */
export function isReadOnly(user) {
  return !!user && READ_ONLY_ROLES.includes(user.role);
}
