from __future__ import annotations

from dataclasses import dataclass
from typing import Set


@dataclass(frozen=True)
class RolePolicy:
    name: str
    label: str
    permissions: Set[str]


ROLES: dict[str, RolePolicy] = {
    "ops_user": RolePolicy(
        name="ops_user",
        label="Operations User",
        permissions={
            "case:create",
            "case:read",
            "case:comment",
            "feedback:submit",
            "validation:confirm",
        },
    ),
    "product_manager": RolePolicy(
        name="product_manager",
        label="Product Manager",
        permissions={
            "case:create",
            "case:read",
            "case:comment",
            "prd:approve",
            "conflict:resolve",
            "ticket:create",
            "ticket:update",
            "knowledge:write",
            "feedback:submit",
            "validation:confirm",
        },
    ),
    "engineer": RolePolicy(
        name="engineer",
        label="Software Engineer",
        permissions={
            "case:create",
            "case:read",
            "case:comment",
            "sandbox:patch",
            "sandbox:test",
            "pr:approve",
            "ticket:create",
            "ticket:update",
            "knowledge:write",
            "eval:run",
            "feedback:submit",
            "audit:read",
        },
    ),
    "admin": RolePolicy(
        name="admin",
        label="Platform Admin",
        permissions={"*"},
    ),
}


def has_permission(role: str, permission: str) -> bool:
    policy = ROLES.get(role)
    if not policy:
        return False
    return "*" in policy.permissions or permission in policy.permissions


def require_permission(role: str, permission: str) -> None:
    if not has_permission(role, permission):
        raise PermissionError(
            f"Role '{role}' does not have permission '{permission}'."
        )


def list_roles() -> list[dict]:
    return [
        {
            "name": p.name,
            "label": p.label,
            "permissions": sorted(p.permissions),
        }
        for p in ROLES.values()
    ]
