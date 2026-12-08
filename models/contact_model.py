"""
modules/melodi_contacts/models/contact_model.py
===============================================
Modèles autonomes du référentiel universel des tiers (Contacts, Adresses, Canaux).
- Zéro FK SQL physique inter-modules (`country_code`, `region_id`, `city_id`, `branch_id`, `avatar_media_id` sont logiques).
- Traçabilité d'origine complète (`source_module`, `source_entity_type`, `source_entity_id`, `source_reference`, `source_url`, `metadata_json`).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, List, Optional

from sqlalchemy import ForeignKey, Index, UniqueConstraint
from core.orm.model import (
    BaseModel,
    Boolean,
    DateTime,
    Integer,
    Mapped,
    String,
    Text,
    mapped_column,
    relationship,
)
from modules.melodi_contacts.config import ContactConfig, ContactTables


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _loads_json(raw: str | None, fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except Exception:
        return fallback


class ContactModel(BaseModel):
    """Tiers universel : particulier (person) ou organisation/entreprise (company)."""

    __tablename__ = ContactTables.CONTACTS
    __table_args__ = (
        UniqueConstraint("code", name=f"uq_{ContactTables.CONTACTS}_code"),
        Index(f"ix_{ContactTables.CONTACTS}_type_active", "contact_type", "is_active"),
        Index(f"ix_{ContactTables.CONTACTS}_email", "email"),
        Index(f"ix_{ContactTables.CONTACTS}_phone", "phone"),
        Index(f"ix_{ContactTables.CONTACTS}_source_module", "source_module"),
        Index(f"ix_{ContactTables.CONTACTS}_source_entity", "source_module", "source_entity_type", "source_entity_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    contact_type: Mapped[str] = mapped_column(String(20), default="person", nullable=False)  # person | company

    display_name: Mapped[str] = mapped_column(String(180), nullable=False)
    first_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    last_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    company_name: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    job_title: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    tax_id: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)

    email: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    mobile: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Rôles transversaux
    is_customer: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_supplier: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_member: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_partner: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    tags_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Lien intra-module (ex: salarié / contact rattaché à une entreprise)
    parent_contact_id: Mapped[Optional[str]] = mapped_column(
        String(64),
        ForeignKey(
            f"{ContactTables.CONTACTS}.id",
            name=f"fk_{ContactTables.CONTACTS}_parent_contact_id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    # Identifiants logiques optionnels inter-modules (zéro FK SQL physique)
    country_code: Mapped[Optional[str]] = mapped_column(String(3), nullable=True)
    region_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    city_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    branch_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    avatar_media_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    # Traçabilité d'origine inter-modules
    source_module: Mapped[str] = mapped_column(
        String(80), default=ContactConfig.DEFAULT_SOURCE_MODULE, nullable=False
    )
    source_entity_type: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    source_entity_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    addresses: Mapped[List["ContactAddressModel"]] = relationship(
        "ContactAddressModel", back_populates="contact", cascade="all, delete-orphan", lazy="selectin"
    )
    channels: Mapped[List["ContactChannelModel"]] = relationship(
        "ContactChannelModel", back_populates="contact", cascade="all, delete-orphan", lazy="selectin"
    )

    def to_dict(self, include_relations: bool = False) -> dict[str, Any]:
        data = {
            "id": self.id,
            "code": self.code,
            "contact_type": self.contact_type,
            "display_name": self.display_name,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "company_name": self.company_name,
            "job_title": self.job_title,
            "tax_id": self.tax_id,
            "email": self.email,
            "phone": self.phone,
            "mobile": self.mobile,
            "website": self.website,
            "notes": self.notes,
            "is_customer": bool(self.is_customer),
            "is_supplier": bool(self.is_supplier),
            "is_member": bool(self.is_member),
            "is_partner": bool(self.is_partner),
            "tags": _loads_json(self.tags_json, []),
            "parent_contact_id": self.parent_contact_id,
            "country_code": self.country_code,
            "region_id": self.region_id,
            "city_id": self.city_id,
            "branch_id": self.branch_id,
            "avatar_media_id": self.avatar_media_id,
            "source_module": self.source_module,
            "source_entity_type": self.source_entity_type,
            "source_entity_id": self.source_entity_id,
            "source_reference": self.source_reference,
            "source_url": self.source_url,
            "metadata": _loads_json(self.metadata_json, {}),
            "is_active": bool(self.is_active),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_relations:
            data["addresses"] = [a.to_dict() for a in (self.addresses or [])]
            data["channels"] = [c.to_dict() for c in (self.channels or [])]
        return data


class ContactAddressModel(BaseModel):
    """Adresse postale rattachée à un contact."""

    __tablename__ = ContactTables.ADDRESSES
    __table_args__ = (Index(f"ix_{ContactTables.ADDRESSES}_contact_id", "contact_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    contact_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey(
            f"{ContactTables.CONTACTS}.id",
            name=f"fk_{ContactTables.ADDRESSES}_contact_id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    label: Mapped[str] = mapped_column(String(40), default="main", nullable=False)
    street: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    street2: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    postal_code: Mapped[Optional[str]] = mapped_column(String(24), nullable=True)
    city_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    region_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    country_code: Mapped[Optional[str]] = mapped_column(String(3), nullable=True)
    city_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    region_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    contact: Mapped["ContactModel"] = relationship("ContactModel", back_populates="addresses")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "contact_id": self.contact_id,
            "label": self.label,
            "street": self.street,
            "street2": self.street2,
            "postal_code": self.postal_code,
            "city_name": self.city_name,
            "region_name": self.region_name,
            "country_code": self.country_code,
            "city_id": self.city_id,
            "region_id": self.region_id,
            "is_default": bool(self.is_default),
        }


class ContactChannelModel(BaseModel):
    """Canal de communication supplémentaire (email, WhatsApp, téléphone, LinkedIn...)."""

    __tablename__ = ContactTables.CHANNELS
    __table_args__ = (Index(f"ix_{ContactTables.CHANNELS}_contact_id", "contact_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    contact_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey(
            f"{ContactTables.CONTACTS}.id",
            name=f"fk_{ContactTables.CHANNELS}_contact_id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    channel_type: Mapped[str] = mapped_column(String(30), default="phone", nullable=False)
    value: Mapped[str] = mapped_column(String(200), nullable=False)
    label: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    contact: Mapped["ContactModel"] = relationship("ContactModel", back_populates="channels")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "contact_id": self.contact_id,
            "channel_type": self.channel_type,
            "value": self.value,
            "label": self.label,
            "is_primary": bool(self.is_primary),
        }
