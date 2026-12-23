"""ORM models for the Accom by Emlen API.

Extracted verbatim from app.py so the data model lives in one place and the
main module stays focused on routes. app.py re-exports everything here, so
existing ``from app import <Model>`` imports (alembic, migrations) keep working.
"""
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

import catalogue_index
import bulk_import_store


class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(250), unique=True, index=True)
    username: Mapped[str | None] = mapped_column(String(40), unique=True, index=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(30), default='student')
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    auth_version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class StudentProfile(Base):
    __tablename__='student_profiles'
    student_id: Mapped[int]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),primary_key=True)
    phone: Mapped[str]=mapped_column(String(50),default='')
    university: Mapped[str]=mapped_column(String(180),default='')
    course: Mapped[str]=mapped_column(String(180),default='')
    country: Mapped[str]=mapped_column(String(100),default='')

class StudentTenancy(Base):
    __tablename__='student_tenancies'
    id: Mapped[int]=mapped_column(primary_key=True)
    student_id: Mapped[int]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),index=True)
    property_name: Mapped[str]=mapped_column(String(220))
    city: Mapped[str]=mapped_column(String(120))
    room_type: Mapped[str]=mapped_column(String(30))
    weekly_rent: Mapped[Decimal]=mapped_column(Numeric(10,2))
    move_in: Mapped[date]=mapped_column(Date)
    tenancy_end: Mapped[date]=mapped_column(Date)
    address: Mapped[str]=mapped_column(String(350))
    description: Mapped[str]=mapped_column(Text)
    status: Mapped[str]=mapped_column(String(30),default='submitted')
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))

class StudentInternship(Base):
    __tablename__='student_internships'
    __table_args__=(UniqueConstraint('student_id','programme'),)
    id: Mapped[int]=mapped_column(primary_key=True)
    student_id: Mapped[int]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),index=True)
    programme: Mapped[str]=mapped_column(String(40))
    status: Mapped[str]=mapped_column(String(30),default='submitted')
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))

class Property(Base):
    __tablename__ = 'properties'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(220))
    slug: Mapped[str] = mapped_column(String(240), unique=True, index=True)
    city: Mapped[str] = mapped_column(String(120), index=True)
    country: Mapped[str] = mapped_column(String(90), default='United Kingdom')
    address: Mapped[str] = mapped_column(Text, default='')
    postcode: Mapped[str] = mapped_column(String(30), default='')
    university: Mapped[str] = mapped_column(String(180), default='')
    description: Mapped[str] = mapped_column(Text, default='')
    content_overrides: Mapped[dict] = mapped_column(JSON, default=dict)
    visual_styles: Mapped[dict] = mapped_column(JSON,default=dict,nullable=False)
    published_snapshot: Mapped[dict | None] = mapped_column(JSON,nullable=True)
    published_version: Mapped[int | None] = mapped_column(Integer,nullable=True)
    custom_layers: Mapped[list] = mapped_column(JSON,default=list,nullable=False)
    highlights: Mapped[list] = mapped_column(JSON, default=list)
    highlight_descriptions: Mapped[list] = mapped_column(JSON, default=list)
    amenities: Mapped[list] = mapped_column(JSON, default=list)
    policies: Mapped[list] = mapped_column(JSON, default=list)
    payment_policies: Mapped[list] = mapped_column(JSON,default=list,nullable=False)
    ambassadors: Mapped[list] = mapped_column(JSON,default=list,nullable=False)
    section_order: Mapped[list] = mapped_column(JSON,default=list,nullable=False)
    faq: Mapped[list] = mapped_column(JSON, default=list)
    landmarks: Mapped[list] = mapped_column(JSON, default=list)
    gallery: Mapped[list] = mapped_column(JSON, default=list)
    floorplans: Mapped[list] = mapped_column(JSON, default=list)
    tour_url: Mapped[str] = mapped_column(Text, default='')
    offers: Mapped[list] = mapped_column(JSON, default=list)
    reviews: Mapped[list] = mapped_column(JSON, default=list)
    review_source_url: Mapped[str] = mapped_column(Text, default='')
    review_score: Mapped[Decimal | None] = mapped_column(Numeric(3,1), nullable=True)
    review_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    seo_title: Mapped[str] = mapped_column(String(250), default='')
    meta_description: Mapped[str] = mapped_column(String(400), default='')
    noindex: Mapped[bool] = mapped_column(Boolean, default=False)
    nofollow: Mapped[bool] = mapped_column(Boolean, default=False)
    noarchive: Mapped[bool] = mapped_column(Boolean, default=False)
    noimageindex: Mapped[bool] = mapped_column(Boolean, default=False)
    nosnippet: Mapped[bool] = mapped_column(Boolean, default=False)
    static_sections: Mapped[list] = mapped_column(JSON, default=list)
    canonical_override: Mapped[str] = mapped_column(Text, default='')
    published: Mapped[bool] = mapped_column(Boolean, default=False)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    edit_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    rooms: Mapped[list['Room']] = relationship(back_populates='property', cascade='all, delete-orphan')

class Room(Base):
    __tablename__ = 'rooms'
    id: Mapped[int] = mapped_column(primary_key=True)
    property_id: Mapped[int] = mapped_column(ForeignKey('properties.id'), index=True)
    name: Mapped[str] = mapped_column(String(180))
    room_type: Mapped[str] = mapped_column(String(40), default='En suite')
    details: Mapped[str] = mapped_column(Text, default='')
    size_sqm: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    kitchen: Mapped[str] = mapped_column(String(70), default='')
    bathroom: Mapped[str] = mapped_column(String(70), default='')
    price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default='GBP')
    price_period: Mapped[str] = mapped_column(String(20), default='week')
    available_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    availability: Mapped[str] = mapped_column(String(30), default='enquire')
    rate_checked_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_url: Mapped[str] = mapped_column(Text, default='')
    image_url: Mapped[str] = mapped_column(Text, default='')
    image_alt: Mapped[str] = mapped_column(String(240), default='')
    image_layout: Mapped[str] = mapped_column(String(15), default='regular')
    tenancies: Mapped[list] = mapped_column(JSON,default=list,nullable=False)
    edit_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    property: Mapped[Property] = relationship(back_populates='rooms')

CATALOGUE_INDEX_TABLES = catalogue_index.install(Base.metadata)
BULK_IMPORT_TABLES = bulk_import_store.install(Base.metadata)

class Enquiry(Base):
    __tablename__ = 'enquiries'
    id: Mapped[int] = mapped_column(primary_key=True)
    property_id: Mapped[int] = mapped_column(ForeignKey('properties.id'), index=True)
    room_id: Mapped[int | None] = mapped_column(ForeignKey('rooms.id'), nullable=True)
    student_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    assigned_to_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    name: Mapped[str] = mapped_column(String(160))
    email: Mapped[str] = mapped_column(String(250), index=True)
    phone: Mapped[str] = mapped_column(String(50), default='')
    university: Mapped[str] = mapped_column(String(180), default='')
    move_in_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    message: Mapped[str] = mapped_column(Text, default='')
    status: Mapped[str] = mapped_column(String(30), default='new')
    booking_reference: Mapped[str] = mapped_column(String(120), default='')
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    consent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class SavedProperty(Base):
    __tablename__ = 'saved_properties'
    __table_args__ = (UniqueConstraint('student_id','property_id'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    property_id: Mapped[int] = mapped_column(ForeignKey('properties.id'), index=True)

class Cashback(Base):
    __tablename__ = 'cashbacks'
    id: Mapped[int] = mapped_column(primary_key=True)
    enquiry_id: Mapped[int] = mapped_column(ForeignKey('enquiries.id'), unique=True)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(12,2), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default='GBP')
    status: Mapped[str] = mapped_column(String(30), default='under_review')
    notes: Mapped[str] = mapped_column(Text, default='')

class EmailVerification(Base):
    __tablename__ = 'email_verifications'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

class RateEvent(Base):
    __tablename__ = 'rate_events'
    id: Mapped[int] = mapped_column(primary_key=True)
    fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(35), index=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class EnquiryNote(Base):
    __tablename__ = 'enquiry_notes'
    id: Mapped[int] = mapped_column(primary_key=True)
    enquiry_id: Mapped[int] = mapped_column(ForeignKey('enquiries.id'), index=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class MediaAsset(Base):
    __tablename__='media_assets'
    id:Mapped[int]=mapped_column(primary_key=True)
    object_key:Mapped[str]=mapped_column(String(200),unique=True)
    filename:Mapped[str]=mapped_column(String(220))
    mime_type:Mapped[str]=mapped_column(String(70))
    alt:Mapped[str]=mapped_column(String(240),default='')
    bytes:Mapped[int]=mapped_column(Integer)
    uploaded_by:Mapped[int]=mapped_column(ForeignKey('users.id'))
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))

class ContentTemplate(Base):
    __tablename__='content_templates'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(160))
    source_html:Mapped[str]=mapped_column(Text)
    sections:Mapped[list]=mapped_column(JSON,default=list)
    fields:Mapped[list]=mapped_column(JSON,default=list)
    approved:Mapped[bool]=mapped_column(Boolean,default=False)
    updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))

class EditorialPage(Base):
    __tablename__='editorial_pages'
    id:Mapped[int]=mapped_column(primary_key=True)
    page_module:Mapped[str]=mapped_column(String(20),nullable=False,default='category')
    template_id:Mapped[int]=mapped_column(ForeignKey('content_templates.id'))
    title:Mapped[str]=mapped_column(String(220))
    slug:Mapped[str]=mapped_column(String(240),unique=True)
    values:Mapped[dict]=mapped_column(JSON,default=dict)
    seo_title:Mapped[str]=mapped_column(String(250),default='')
    meta_description:Mapped[str]=mapped_column(String(400),default='')
    noindex:Mapped[bool]=mapped_column(Boolean,default=False)
    published:Mapped[bool]=mapped_column(Boolean,default=False)
    archived:Mapped[bool]=mapped_column(Boolean,default=False)
    edit_version:Mapped[int]=mapped_column(Integer,default=1,nullable=False)
    published_html:Mapped[str | None]=mapped_column(Text,nullable=True)
    published_version:Mapped[int | None]=mapped_column(Integer,nullable=True)
    published_noindex:Mapped[bool | None]=mapped_column(Boolean,nullable=True)

class CmsDefaults(Base):
    __tablename__='cms_defaults'
    id:Mapped[int]=mapped_column(primary_key=True)
    version:Mapped[int]=mapped_column(Integer,nullable=False,default=1)
    static_sections:Mapped[list]=mapped_column(JSON,nullable=False,default=list)
    shared_copy:Mapped[dict]=mapped_column(JSON,nullable=False,default=dict)
    section_order:Mapped[list]=mapped_column(JSON,nullable=False,default=list)

class SharedBinding(Base):
    __tablename__='shared_bindings'
    property_id:Mapped[int]=mapped_column(ForeignKey('properties.id',ondelete='CASCADE'),primary_key=True)
    keys:Mapped[list]=mapped_column(JSON,nullable=False,default=list)

class SeoRedirect(Base):
    __tablename__='seo_redirects'
    id:Mapped[int]=mapped_column(primary_key=True)
    source:Mapped[str]=mapped_column(String(280),unique=True,nullable=False)
    destination:Mapped[str]=mapped_column(String(280),nullable=False)
    status_code:Mapped[int]=mapped_column(Integer,nullable=False,default=301)
    active:Mapped[bool]=mapped_column(Boolean,nullable=False,default=True)
    version:Mapped[int]=mapped_column(Integer,nullable=False,default=1)

class Audit(Base):
    __tablename__ = 'audit_logs'
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    event: Mapped[str] = mapped_column(String(90))
    reference: Mapped[str] = mapped_column(String(140))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class GeneralEnquiry(Base):
    """A general enquiry from the public marketing/static site, not tied to a
    specific published listing (unlike Enquiry). Captures contact details, the
    page it came from (source) for attribution, a GDPR consent timestamp and a
    status pipeline the team works through in the admin."""
    __tablename__ = 'general_enquiries'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    email: Mapped[str] = mapped_column(String(250), index=True)
    phone: Mapped[str] = mapped_column(String(50), default='')
    subject: Mapped[str] = mapped_column(String(180), default='')
    message: Mapped[str] = mapped_column(Text, default='')
    source: Mapped[str] = mapped_column(String(250), default='')
    status: Mapped[str] = mapped_column(String(30), default='new', index=True)
    assigned_to_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    consent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)


__all__ = [
    'Base',
    'User',
    'StudentProfile',
    'StudentTenancy',
    'StudentInternship',
    'Property',
    'Room',
    'Enquiry',
    'SavedProperty',
    'Cashback',
    'EmailVerification',
    'RateEvent',
    'EnquiryNote',
    'MediaAsset',
    'ContentTemplate',
    'EditorialPage',
    'CmsDefaults',
    'SharedBinding',
    'SeoRedirect',
    'Audit',
    'GeneralEnquiry',
    'CATALOGUE_INDEX_TABLES',
    'BULK_IMPORT_TABLES',
]
