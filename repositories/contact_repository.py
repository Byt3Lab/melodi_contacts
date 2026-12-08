from __future__ import annotations

from typing import Any, Sequence

from sqlalchemy import delete as sqla_delete, func, or_, select

from modules.melodi_contacts.config import ContactConfig
from modules.melodi_contacts.models.contact_model import (
    ContactAddressModel,
    ContactChannelModel,
    ContactModel,
)


class ContactRepository:
    def __init__(self, module: Any) -> None:
        self.module = module

    def _clamp_pagination(self, limit: int | None, offset: int | None) -> tuple[int, int]:
        lim = ContactConfig.DEFAULT_LIMIT if limit is None else max(1, min(int(limit), ContactConfig.MAX_LIMIT))
        off = 0 if offset is None else max(0, int(offset))
        return lim, off

    async def get_stats(self) -> dict[str, int]:
        async with self.module.app.db.get_session() as session:
            total = int((await session.execute(select(func.count(ContactModel.id)))).scalar() or 0)
            persons = int(
                (await session.execute(select(func.count(ContactModel.id)).where(ContactModel.contact_type == "person"))).scalar()
                or 0
            )
            companies = int(
                (await session.execute(select(func.count(ContactModel.id)).where(ContactModel.contact_type == "company"))).scalar()
                or 0
            )
            customers = int(
                (await session.execute(select(func.count(ContactModel.id)).where(ContactModel.is_customer.is_(True)))).scalar()
                or 0
            )
            return {"total": total, "persons": persons, "companies": companies, "customers": customers}

    async def list_contacts(
        self,
        *,
        search: str | None = None,
        contact_type: str | None = None,
        is_customer: bool | None = None,
        is_supplier: bool | None = None,
        is_member: bool | None = None,
        is_partner: bool | None = None,
        source_module: str | None = None,
        branch_id: str | None = None,
        active_only: bool = False,
        ids: Sequence[str] | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> tuple[list[ContactModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            stmt = select(ContactModel)
            if active_only:
                stmt = stmt.where(ContactModel.is_active.is_(True))
            if contact_type in ContactConfig.VALID_TYPES:
                stmt = stmt.where(ContactModel.contact_type == contact_type)
            if is_customer is True:
                stmt = stmt.where(ContactModel.is_customer.is_(True))
            if is_supplier is True:
                stmt = stmt.where(ContactModel.is_supplier.is_(True))
            if is_member is True:
                stmt = stmt.where(ContactModel.is_member.is_(True))
            if is_partner is True:
                stmt = stmt.where(ContactModel.is_partner.is_(True))
            if source_module:
                stmt = stmt.where(ContactModel.source_module == source_module.strip())
            if branch_id:
                stmt = stmt.where(ContactModel.branch_id == branch_id.strip())
            if ids:
                norm_ids = [str(i).strip() for i in ids if i]
                if norm_ids:
                    stmt = stmt.where(ContactModel.id.in_(norm_ids))
            if search:
                q = search.strip().lower()
                stmt = stmt.where(
                    or_(
                        func.lower(ContactModel.display_name).contains(q),
                        func.lower(func.coalesce(ContactModel.code, "")).contains(q),
                        func.lower(func.coalesce(ContactModel.email, "")).contains(q),
                        func.lower(func.coalesce(ContactModel.phone, "")).contains(q),
                        func.lower(func.coalesce(ContactModel.company_name, "")).contains(q),
                        func.lower(func.coalesce(ContactModel.source_reference, "")).contains(q),
                    )
                )

            total = int((await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar() or 0)
            rows = (
                await session.execute(
                    stmt.order_by(ContactModel.display_name.asc()).limit(lim).offset(off)
                )
            ).scalars().all()
            return list(rows), total

    async def get_contact(self, contact_id: str, session: Any = None) -> ContactModel | None:
        if session is not None:
            return (await session.execute(select(ContactModel).where(ContactModel.id == contact_id))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(ContactModel).where(ContactModel.id == contact_id))).scalar_one_or_none()

    async def find_by_email_or_source(
        self,
        *,
        email: str | None = None,
        source_module: str | None = None,
        source_entity_type: str | None = None,
        source_entity_id: str | None = None,
    ) -> ContactModel | None:
        async with self.module.app.db.get_session() as session:
            if source_module and source_entity_id:
                stmt = select(ContactModel).where(
                    ContactModel.source_module == source_module,
                    ContactModel.source_entity_id == source_entity_id,
                )
                if source_entity_type:
                    stmt = stmt.where(ContactModel.source_entity_type == source_entity_type)
                found = (await session.execute(stmt.limit(1))).scalar_one_or_none()
                if found:
                    return found
            if email:
                return (
                    await session.execute(
                        select(ContactModel).where(func.lower(ContactModel.email) == email.strip().lower()).limit(1)
                    )
                ).scalar_one_or_none()
            return None

    async def create_contact(self, data: dict[str, Any], session: Any = None) -> ContactModel:
        if session is not None:
            obj = ContactModel(**data)
            session.add(obj)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own:
            obj = ContactModel(**data)
            own.add(obj)
            await own.commit()
            await own.refresh(obj)
            return obj

    async def update_contact(self, contact_id: str, data: dict[str, Any], session: Any = None) -> ContactModel | None:
        if session is not None:
            obj = await self.get_contact(contact_id, session=session)
            if not obj:
                return None
            for k, v in data.items():
                setattr(obj, k, v)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own:
            obj = await self.get_contact(contact_id, session=own)
            if not obj:
                return None
            for k, v in data.items():
                setattr(obj, k, v)
            await own.commit()
            await own.refresh(obj)
            return obj

    async def delete_contact(self, contact_id: str, session: Any) -> None:
        await session.execute(sqla_delete(ContactModel).where(ContactModel.id == contact_id))

    async def add_address(self, contact_id: str, data: dict[str, Any]) -> ContactAddressModel:
        async with self.module.app.db.get_session() as session:
            obj = ContactAddressModel(contact_id=contact_id, **data)
            session.add(obj)
            await session.commit()
            await session.refresh(obj)
            return obj

    async def delete_address(self, address_id: int) -> bool:
        async with self.module.app.db.get_session() as session:
            res = await session.execute(sqla_delete(ContactAddressModel).where(ContactAddressModel.id == int(address_id)))
            await session.commit()
            return (res.rowcount or 0) > 0

    async def add_channel(self, contact_id: str, data: dict[str, Any]) -> ContactChannelModel:
        async with self.module.app.db.get_session() as session:
            obj = ContactChannelModel(contact_id=contact_id, **data)
            session.add(obj)
            await session.commit()
            await session.refresh(obj)
            return obj

    async def delete_channel(self, channel_id: int) -> bool:
        async with self.module.app.db.get_session() as session:
            res = await session.execute(sqla_delete(ContactChannelModel).where(ContactChannelModel.id == int(channel_id)))
            await session.commit()
            return (res.rowcount or 0) > 0
