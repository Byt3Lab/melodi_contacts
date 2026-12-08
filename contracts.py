from __future__ import annotations

from typing import Any, List, Optional, TypedDict


class ListContactsPayload(TypedDict, total=False):
    search: str
    contact_type: str
    is_customer: bool
    is_supplier: bool
    is_member: bool
    is_partner: bool
    source_module: str
    branch_id: str
    active_only: bool
    ids: List[str]
    limit: int
    offset: int


class BeforeDeleteFilterPayload(TypedDict, total=False):
    entity: Any
    entity_id: Any
    session: Any
    allowed: bool
    reason: Optional[str]
