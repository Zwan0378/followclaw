"""
High-level database operations used by multiple feature modules.

Empty for MVP — each feature module currently handles its own queries
in its services.py. As the codebase grows, common patterns (e.g.
soft-delete, audit logging, optimistic locking) will move here so all
features share one implementation.

Examples of what would live here:
  - soft_delete(model, id)        — set is_deleted=True
  - bulk_upsert(model, rows)      — INSERT … ON CONFLICT UPDATE
  - audit_log(action, user, ...)  — append to an audit trail table
"""
