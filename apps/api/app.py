"""Accom by Emlen: property directory, student portal and listing operations API.

This first implementation intentionally excludes rent collection and booking confirmation.
"""
import os
import re
from types import SimpleNamespace
from urllib.parse import urlsplit
import json
import hashlib
import io
import csv
import uuid
import boto3
from PIL import Image, UnidentifiedImageError
import secrets
import smtplib
from functools import lru_cache
from pathlib import Path
from bs4 import BeautifulSoup
from email.message import EmailMessage
from html import escape
from urllib.parse import quote
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal

import jwt
from alembic.config import Config as AlembicConfig
from alembic.script import ScriptDirectory
from argon2 import PasswordHasher
from fastapi import Depends, FastAPI, HTTPException, Query, Request, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, PlainTextResponse, Response, RedirectResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field, field_validator, ConfigDict
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, JSON, Numeric, String, Text, UniqueConstraint, create_engine, func, or_, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker
from sqlalchemy.pool import StaticPool
from original_runtime import render_property
from page_content import describe, valid_overrides, SECTIONS, FIELD_BY_KEY, valid_styles
from custom_canvas import valid_blocks
from archive_runtime import render_archive, city_slug
from latest_property_runtime import render_latest
from pricing_binding import starting_rate
from native_layout import ORDER as NATIVE_LAYOUT_ORDER,validate_layout
from template_sample import template_sample, should_autofill_template, listing2_sample, should_prefill_listing2, listing2_photo, listing2_room_samples
from editor_preview import render_draft, draft_values
from demo_seed import seed_kingston
from project_inspector import inspect_project, extract_html_from_zip

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./accom-local.db')
JWT_SECRET = os.getenv('JWT_SECRET', '')
ADMIN_EMAIL = os.getenv('ADMIN_EMAIL', '')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', '')
ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', '')
LOCAL_DEMO_MODE = os.getenv('LOCAL_DEMO_MODE', '0') == '1'
DEMO_ADMIN_USERNAME = os.getenv('DEMO_ADMIN_USERNAME', 'Admin')
DEMO_ADMIN_PASSWORD = os.getenv('DEMO_ADMIN_PASSWORD', '')
DEMO_ADMIN_EMAIL = 'demo-admin@accom.example'
CORS_ORIGIN = os.getenv('CORS_ORIGIN', 'http://localhost:5173')
PUBLIC_SITE_URL = os.getenv('PUBLIC_SITE_URL', 'https://accombyemlen.com').rstrip('/')
APP_ENVIRONMENT = os.getenv('APP_ENVIRONMENT','development')
SMTP_HOST = os.getenv('SMTP_HOST', '')
SMTP_FROM = os.getenv('SMTP_FROM', '')
SUPPORT_EMAIL = os.getenv('SUPPORT_EMAIL', '')
S3_ENDPOINT_URL = os.getenv('S3_ENDPOINT_URL','')
S3_BUCKET = os.getenv('S3_BUCKET','accom-assets')
S3_ACCESS_KEY = os.getenv('S3_ACCESS_KEY','')
S3_SECRET_KEY = os.getenv('S3_SECRET_KEY','')
SQLITE = DATABASE_URL.startswith('sqlite')
engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False} if SQLITE else {}, poolclass=StaticPool if DATABASE_URL == 'sqlite:///:memory:' else None)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
ph = PasswordHasher()
auth_scheme = HTTPBearer(auto_error=False)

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

app = FastAPI(title='Accom by Emlen API', version='0.1.0')
app.add_middleware(CORSMiddleware, allow_origins=[CORS_ORIGIN], allow_credentials=True, allow_methods=['GET','POST','PATCH','DELETE'], allow_headers=['Authorization','Content-Type'])

def local_demo_enabled():
    # Short demo credentials are never available in a production environment.
    return (APP_ENVIRONMENT == 'development' and LOCAL_DEMO_MODE
            and CORS_ORIGIN.rstrip('/') in ('http://localhost:8081','http://127.0.0.1:8081',
                                            'http://localhost:5173','http://127.0.0.1:5173'))

def _validate_hosted_settings() -> None:
    """Fail closed for publicly hosted deployments and reject demo credentials."""
    if APP_ENVIRONMENT not in ('staging', 'production'):
        return
    if (not DATABASE_URL.startswith('postgresql+psycopg://')
            or not JWT_SECRET or len(JWT_SECRET) < 32
            or not ADMIN_EMAIL or not ADMIN_PASSWORD or len(ADMIN_PASSWORD) < 12
            or not S3_ENDPOINT_URL or not S3_ACCESS_KEY or not S3_SECRET_KEY
            or LOCAL_DEMO_MODE or os.getenv('SEED_ACCOM_DEMO') == '1'
            or os.getenv('ALLOW_BOOTSTRAP_SCHEMA') == '1'):
        raise RuntimeError('Hosted Accom requires secure DB, media storage, Admin and no demo mode')
    if any(marker in value.upper() for value in (
            DATABASE_URL, JWT_SECRET, ADMIN_PASSWORD, S3_ACCESS_KEY, S3_SECRET_KEY
        ) for marker in ('REPLACE_WITH', 'CHANGE_ME')):
        raise RuntimeError('Hosted Accom configuration contains placeholder credentials')
    if (not CORS_ORIGIN.startswith('https://')
            or not PUBLIC_SITE_URL.startswith('https://')):
        raise RuntimeError('Hosted Accom requires HTTPS public and CORS origins')


def clean_username(raw: str | None, *, reserved: bool = False) -> str | None:
    if not raw: return None
    name=raw.strip().lower()
    if not re.fullmatch(r'[a-z][a-z0-9_.-]{2,31}',name):
        raise HTTPException(422,'Username must have 3–32 characters and begin with a letter')
    if not reserved and name in ('admin','administrator','root','system','support','accom'):
        raise HTTPException(422,'This username is reserved')
    return name

@app.on_event('startup')
def startup():
    _validate_hosted_settings()
    if SQLITE or os.getenv('ALLOW_BOOTSTRAP_SCHEMA') == '1':
        Base.metadata.create_all(engine)  # tests/local only; production runs Alembic before start
    if ADMIN_EMAIL and ADMIN_PASSWORD and len(ADMIN_PASSWORD) >= 12:
        with SessionLocal() as db:
            main_admin=db.scalar(select(User).where(User.email==ADMIN_EMAIL.lower()))
            if not main_admin:
                username=clean_username(ADMIN_USERNAME,reserved=True)
                if username and db.scalar(select(User).where(User.username==username)):
                    raise RuntimeError('ADMIN_USERNAME already assigned to a different user')
                db.add(User(name='Administrator',email=ADMIN_EMAIL.lower(),username=username,
                            password_hash=ph.hash(ADMIN_PASSWORD),role='admin',email_verified=True))
                db.commit()
            elif ADMIN_USERNAME and main_admin.role=='admin' and not main_admin.username:
                username=clean_username(ADMIN_USERNAME,reserved=True)
                if not db.scalar(select(User).where(User.username==username)):
                    main_admin.username=username
                    db.commit()
    # Demo account is explicitly local and becomes inactive outside demo mode.
    with SessionLocal() as db:
        demo=db.scalar(select(User).where(User.email==DEMO_ADMIN_EMAIL))
        if local_demo_enabled():
            username=clean_username(DEMO_ADMIN_USERNAME,reserved=True)
            if not DEMO_ADMIN_PASSWORD or len(DEMO_ADMIN_PASSWORD)<8:
                raise RuntimeError('DEMO_ADMIN_PASSWORD must have at least 8 characters')
            clash=db.scalar(select(User).where(User.username==username))
            if clash and (not demo or clash.id!=demo.id):
                raise RuntimeError('Demo username already assigned to another user')
            if not demo:
                db.add(User(name='Local demo administrator',email=DEMO_ADMIN_EMAIL,
                            username=username,password_hash=ph.hash(DEMO_ADMIN_PASSWORD),
                            role='admin',email_verified=True))
            else:
                demo.username=username;demo.active=True
                demo.password_hash=ph.hash(DEMO_ADMIN_PASSWORD)
                demo.auth_version+=1
            db.commit()
        elif demo and demo.active:
            demo.active=False;demo.auth_version+=1;db.commit()

    if APP_ENVIRONMENT=='production':
        _reset_old_listing_drafts()
        _create_southall_reference_draft()
        _clean_southall_reference_copy()

    if APP_ENVIRONMENT=='development' and os.getenv('SEED_ACCOM_DEMO')=='1':
        with SessionLocal() as db:
            seed_kingston(db,Property,Room)

def get_db():
    with SessionLocal() as db:
        yield db

def require_user(creds: HTTPAuthorizationCredentials | None = Depends(auth_scheme), db: Session = Depends(get_db)) -> User:
    if not creds or not JWT_SECRET or len(JWT_SECRET) < 32:
        raise HTTPException(401,'Sign in required')
    try:
        payload=jwt.decode(creds.credentials,JWT_SECRET,algorithms=['HS256'])
        user=db.get(User,int(payload['sub']))
        if not user or not user.active or payload.get('av') != user.auth_version:
            raise ValueError('inactive')
        if user.email==DEMO_ADMIN_EMAIL and not local_demo_enabled():
            raise ValueError('demo account disabled')
        return user
    except Exception:
        raise HTTPException(401,'Invalid or expired session')

def require_admin(user: User=Depends(require_user)) -> User:
    if user.role not in ('admin','editor'):
        raise HTTPException(403,'Staff only')
    return user

def require_manager(user: User=Depends(require_user)) -> User:
    if user.role!='admin':
        raise HTTPException(403,'Admin only')
    return user

def log(db: Session, user: User, event: str, reference: str):
    db.add(Audit(actor_id=user.id,event=event,reference=reference))

def token(user):
    if len(JWT_SECRET) < 32:
        raise HTTPException(503,'Configure JWT_SECRET before accepting logins')
    return jwt.encode({'sub':str(user.id),'role':user.role,'av':user.auth_version,'exp':datetime.now(timezone.utc)+timedelta(hours=8)},JWT_SECRET,algorithm='HS256')

def user_json(u):
    return {'id':u.id,'name':u.name,'email':u.email,'username':u.username,'role':u.role,'active':u.active,'email_verified':u.email_verified}

def room_json(r):
    return {'id':r.id,'property_id':r.property_id,'name':r.name,'room_type':r.room_type,'details':r.details,'size_sqm':float(r.size_sqm) if r.size_sqm is not None else None,'kitchen':r.kitchen,'bathroom':r.bathroom,'price':float(r.price) if r.price is not None else None,'currency':r.currency,'price_period':r.price_period,'available_from':r.available_from.isoformat() if r.available_from else None,'availability':r.availability,'rate_checked_at':r.rate_checked_at.isoformat() if r.rate_checked_at else None,'source_url':r.source_url,'image_url':r.image_url,'image_alt':r.image_alt,'image_layout':r.image_layout,'tenancies':r.tenancies or [],'edit_version':r.edit_version,'active':r.active}

def _public_rooms(p):
    return [r for r in p.rooms if r.active and r.availability != 'unavailable']

def _headline_rate(p):
    return starting_rate(_public_rooms(p))

# Snapshot approved content and inventory. Operational room withdrawals are
# always honoured immediately, even while a newer draft awaits publication.
PUBLICATION_FIELDS = ('name','slug','city','country','address','postcode','university','description',
    'gallery','highlights','highlight_descriptions','amenities','policies','payment_policies','ambassadors','section_order','faq','landmarks','floorplans',
    'tour_url','offers','reviews','review_source_url','review_score','review_count','content_overrides',
    'visual_styles','custom_layers','seo_title','meta_description','noindex','nofollow','noarchive',
    'noimageindex','nosnippet','static_sections','canonical_override','is_demo')

def capture_property_snapshot(p):
    fields={key:getattr(p,key) for key in PUBLICATION_FIELDS}
    if fields['review_score'] is not None:fields['review_score']=float(fields['review_score'])
    fields['custom_layers']=[b for b in (fields['custom_layers'] or []) if not b.get('hidden')]
    fields['rooms']=[room_json(r) for r in p.rooms if r.active and r.availability!='unavailable']
    return fields

def published_property(p):
    if not isinstance(p,Property):return p
    data=p.published_snapshot
    if not isinstance(data,dict):
        # Compatibility with legacy rows until their transactional migration is complete.
        data=capture_property_snapshot(p)
    fields={key:data.get(key,[] if key in ('payment_policies','ambassadors','section_order') else None) for key in PUBLICATION_FIELDS}
    live={r.id:r for r in p.rooms}
    rooms=[]
    for value in data.get('rooms',[]):
        r=live.get(value['id'])
        if not r or not r.active or r.availability=='unavailable':continue
        record=dict(value)
        # An approved room that now requires confirmation must not advertise
        # an available rate. Conversely, newly available rooms need approval.
        if r.availability!='available':record['availability']=r.availability
        for key in ('available_from','rate_checked_at'):
            record[key]=date.fromisoformat(record[key]) if record.get(key) else None
        if record.get('price') is not None:record['price']=Decimal(str(record['price']))
        rooms.append(SimpleNamespace(**record))
    return SimpleNamespace(**fields,id=p.id,rooms=rooms,published=p.published,archived=p.archived,
        edit_version=p.published_version or p.edit_version,verified_at=p.verified_at)

def prop_json(p, detail=False, staff=False):
    if not staff and isinstance(p,Property) and p.published:p=published_property(p)
    rooms=[room_json(r) for r in p.rooms if staff or (r.active and r.availability!='unavailable')]
    price,currency,period,note=_headline_rate(p)
    d={'id':p.id,'name':p.name,'slug':p.slug,'city':p.city,'country':p.country,'address':p.address,'postcode':p.postcode,'university':p.university,'description':p.description,'gallery':p.gallery,'published':p.published,'archived':p.archived,'is_demo':p.is_demo,'edit_version':p.edit_version,'verified_at':p.verified_at.isoformat() if p.verified_at else None,'from_price':price,'price_note':note,'currency':currency,'price_period':period}
    if staff and isinstance(p,Property):d.update({'published_version':p.published_version,'has_unpublished_changes':bool(p.published and p.published_version!=p.edit_version)})
    if detail:d.update({'highlights':p.highlights,'highlight_descriptions':p.highlight_descriptions,'amenities':p.amenities,'policies':p.policies,'payment_policies':p.payment_policies or [],'ambassadors':p.ambassadors or [],'section_order':p.section_order or [],'faq':p.faq,'landmarks':p.landmarks,'floorplans':p.floorplans,'tour_url':p.tour_url,'offers':p.offers,'reviews':p.reviews,'review_source_url':p.review_source_url,'review_score':float(p.review_score) if p.review_score is not None else None,'review_count':p.review_count,'content_overrides':p.content_overrides or {},'visual_styles':p.visual_styles or {},'custom_layers':(p.custom_layers or []) if staff else [b for b in (p.custom_layers or []) if not b.get('hidden')],'seo_title':p.seo_title,'meta_description':p.meta_description,'noindex':p.noindex,'nofollow':p.nofollow,'noarchive':p.noarchive,'noimageindex':p.noimageindex,'nosnippet':p.nosnippet,'static_sections':p.static_sections or [],'canonical_override':p.canonical_override,'rooms':rooms})
    return d

def slugify(t):
    return re.sub(r'^-+|-+$','',re.sub(r'[^a-z0-9]+','-',t.lower()))[:225]

class Credentials(BaseModel):
    identifier: str | None = Field(default=None,max_length=250)
    email: str | None = Field(default=None,max_length=250)
    password: str

class Registration(BaseModel):
    name: str = Field(min_length=2,max_length=150)
    email: EmailStr
    password: str
    username: str | None = Field(default=None,max_length=40)
class MediaInput(BaseModel):
    """An image is both an asset and a per-image layout choice."""
    url: str = Field(min_length=9, max_length=2048)
    alt: str = Field(default='', max_length=240)
    category: str = Field(default='Photos', max_length=100)
    layout: Literal['regular', 'large'] = 'regular'

    @field_validator('url')
    @classmethod
    def valid_web_image(cls, value: str):
        if not (re.fullmatch(r'https://[^\s]+', value) or re.fullmatch(r'/api/media/[1-9][0-9]*',value) or re.fullmatch(r'/api/template-assets/listing2/[1-5]',value) or re.fullmatch(r'/accom-template/assets/[a-z0-9_-]+\.(?:webp|png|jpg)',value)):
            raise ValueError('Use an HTTPS image URL or an image from the Accom media library')
        return value

class PairInput(BaseModel):
    question: str = Field(min_length=2,max_length=240)
    answer: str = Field(min_length=2,max_length=3500)
    popup: str | None = Field(default=None,max_length=3500)
class AmbassadorInput(BaseModel):
    title:str=Field(min_length=2,max_length=180)
    description:str=Field(min_length=2,max_length=1500)
    image_url:str=Field(default='',max_length=2048)
    image_alt:str=Field(default='',max_length=240)

    @field_validator('image_url')
    @classmethod
    def validate_photo(cls,value):
        if value and not (re.fullmatch(r'https://[^\s<>"\']+',value) or re.fullmatch(r'/api/media/[1-9][0-9]*',value)):
            raise ValueError('Use an HTTPS image or uploaded media URL')
        return value

class LandmarkInput(BaseModel):
    name: str = Field(min_length=2,max_length=200)
    detail: str = Field(default='',max_length=240)
    category: str = Field(default='Other',max_length=100)
    icon: str | None = Field(default=None,max_length=40)
    directions_url: str = Field(default='',max_length=2048,pattern=r'^(?:https://[^\s<>"\']+)?(BaseModel):
    title: str = Field(min_length=2,max_length=200)
    description: str = Field(min_length=2,max_length=2500)
    highlight: str = Field(default='',max_length=240)
    valid_until: date | None = None  # legacy compatibility; no longer displayed
    icon: str = Field(default='tag',max_length=40)
    more: bool | None = None
class ReviewInput(BaseModel):
    name: str = Field(min_length=2,max_length=180)
    quote: str = Field(min_length=2,max_length=2000)
    source_url: str = Field(pattern=r'^https://[^\s]+$')

class LinkedRoomPriceInput(BaseModel):
    id:int=Field(ge=1)
    edit_version:int=Field(ge=1)
    price:Decimal | None=Field(default=None,ge=0,le=10000000,max_digits=10,decimal_places=2)

class PropertyInput(BaseModel):
    room_price_updates:list[LinkedRoomPriceInput]=Field(default_factory=list,max_length=100)
    name: str = Field(min_length=3,max_length=220)
    slug: str = ''
    city: str = Field(default='',max_length=120)
    country: str = 'United Kingdom'
    address: str = ''
    postcode: str = ''
    university: str = ''
    description: str = ''
    content_overrides: dict[str,str] = Field(default_factory=dict)
    visual_styles: dict = Field(default_factory=dict)
    custom_layers: list[dict] = Field(default_factory=list)

    @field_validator('custom_layers')
    @classmethod
    def validate_custom_layers(cls,value):
        try:return valid_blocks(value)
        except TypeError:raise ValueError('Invalid custom layer value')

    @field_validator('visual_styles')
    @classmethod
    def validate_visual_styles(cls,value):
        return valid_styles(value)
    highlights: list[str] = Field(default_factory=list)
    highlight_descriptions: list[str] = Field(default_factory=list)
    amenities: list[str] = Field(default_factory=list)
    policies: list[PairInput] = Field(default_factory=list)
    payment_policies: list[PairInput] = Field(default_factory=list,max_length=30)
    ambassadors: list[AmbassadorInput] = Field(default_factory=list,max_length=12)
    section_order:list[str]=Field(default_factory=list,max_length=11)

    @field_validator('section_order')
    @classmethod
    def check_layout(cls,value):return validate_layout(value)
    faq: list[PairInput] = Field(default_factory=list)
    landmarks: list[LandmarkInput] = Field(default_factory=list)
    gallery: list[MediaInput] = Field(default_factory=list)

    @field_validator('gallery')
    @classmethod
    def one_gallery_highlight(cls, value):
        selected=False
        for photo in value:
            if photo.layout=='large':
                if selected:photo.layout='regular'
                selected=True
        return value
    floorplans: list[MediaInput] = Field(default_factory=list)
    tour_url: str = ''
    offers: list[OfferInput] = Field(default_factory=list)
    reviews: list[ReviewInput] = Field(default_factory=list)
    review_source_url: str = ''
    review_score: Decimal | None = Field(default=None,ge=0,le=5)
    review_count: int | None = Field(default=None,ge=0)
    seo_title: str = ''
    meta_description: str = ''
    noindex: bool = False
    nofollow: bool = False
    noarchive: bool = False
    noimageindex: bool = False
    nosnippet: bool = False
    static_sections: list[str] = Field(default_factory=list)
    canonical_override: str = Field(default='',max_length=2048)
    published: bool = False
    is_demo: bool = False
    edit_version: int | None = Field(default=None,ge=1)

    @field_validator('static_sections')
    @classmethod
    def validate_static_sections(cls, value):
        allowed={section_id for section_id,_ in SECTIONS}
        if len(value)>len(allowed) or len(value)!=len(set(value)) or any(item not in allowed for item in value):
            raise ValueError('Invalid or duplicate static page sections')
        return value

    @field_validator('canonical_override')
    @classmethod
    def validate_canonical_override(cls, value):
        if not value:
            return value
        try:
            parsed = urlsplit(value)
        except ValueError as exc:
            raise ValueError('Canonical override must be an absolute HTTPS URL') from exc
        if (parsed.scheme != 'https' or not parsed.hostname or
            parsed.username or parsed.password or parsed.fragment or
            any(char.isspace() or char in ('<', '>', '"', chr(39)) for char in value)):
            raise ValueError('Canonical override must be an absolute HTTPS URL without a fragment')
        return value

    @field_validator('content_overrides')
    @classmethod
    def validate_page_copy(cls, value):
        return valid_overrides(value)

class TenancyInput(BaseModel):
    weeks: int = Field(ge=0,le=104)
    start: str = Field(default='',max_length=80)
    end: str = Field(default='',max_length=80)
    weekly: Decimal | None = Field(default=None,ge=0)
    availability: str = Field(default='Confirm availability',max_length=100)
    illustrative: bool = False

class RoomInput(BaseModel):
    name: str = Field(min_length=2,max_length=180)
    room_type: str = 'En suite'
    details: str = ''
    size_sqm: Decimal | None = Field(default=None,ge=0)
    kitchen: str = ''
    bathroom: str = ''
    price: Decimal | None = Field(default=None,ge=0)
    currency: str = Field(default='GBP',pattern=r'^[A-Z]{3}$')
    price_period: Literal['week','month'] = 'week'
    available_from: date | None = None
    availability: Literal['available','enquire','unavailable'] = 'enquire'
    rate_checked_at: date | None = None
    source_url: str = ''
    image_url: str = ''
    image_alt: str = Field(default='',max_length=240)
    image_layout: Literal['regular','large'] = 'regular'
    tenancies: list[TenancyInput] = Field(default_factory=list,max_length=12)
    edit_version: int | None = Field(default=None,ge=1)
    parent_edit_version: int | None = Field(default=None,ge=1)
    active: bool = True
class EnquiryInput(BaseModel):
    property_id: int
    room_id: int | None = None
    name: str = Field(min_length=2,max_length=160)
    email: EmailStr
    phone: str = Field(default='',max_length=50)
    university: str = ''
    move_in_date: date | None = None
    message: str = Field(default='',max_length=3000)
    consent: bool
class EnquiryUpdate(BaseModel):
    booking_reference: str = Field(default='',max_length=120)
    status: Literal['new','contacted','in_progress','applied','booked','closed'] | None = None
    assigned_to_id: int | None = None
class CashbackInput(BaseModel):
    enquiry_id: int
    amount: Decimal | None = Field(default=None,ge=0)
    currency: str = 'GBP'
    status: Literal['under_review','eligible','approved','paid','ineligible'] = 'under_review'
    notes: str = ''

def _require_publish_ready(p, db):
    errors=[]
    if not p.city or len(p.city.strip())<2:errors.append('City')
    if not p.address or len(p.address.strip())<5:errors.append('Property address')
    if not p.description or len(p.description.strip())<25:errors.append('Description (at least 25 characters)')
    if not p.gallery:errors.append('At least one approved property photo')
    if p.is_demo:errors.append('Convert demonstration listing to verified property before publishing')
    if any(str(photo.get('url','')).startswith('/api/template-assets/listing2/') for photo in (p.gallery or [])+(p.floorplans or [])):errors.append('Replace original template photos with approved property photos')
    if any(str(r.image_url or '').startswith('/api/template-assets/listing2/') for r in p.rooms):errors.append('Replace original template room photos with approved property photos')
    if any(t.get('illustrative') for r in p.rooms for t in (r.tenancies or [])):
        errors.append('Illustrative tenancy prices cannot be published')
    rooms=db.scalars(select(Room).where(Room.property_id==p.id,Room.active.is_(True))).all()
    if not rooms:errors.append('At least one active room')
    if errors:raise HTTPException(422,'Complete before publishing: '+', '.join(errors))

def _fingerprint(request):
    # Avoid trusting client-supplied X-Forwarded-For headers.
    address=request.client.host if request.client else 'unknown'
    return hashlib.sha256((JWT_SECRET+address).encode()).hexdigest()

def _throttle(db, request, action, limit, minutes):
    key=_fingerprint(request)
    since=datetime.now(timezone.utc)-timedelta(minutes=minutes)
    count=db.scalar(select(func.count(RateEvent.id)).where(RateEvent.fingerprint==key,RateEvent.action==action,RateEvent.at>=since)) or 0
    if count>=limit:raise HTTPException(429,'Too many requests. Try again later.')
    db.add(RateEvent(fingerprint=key,action=action));db.commit()

def _claim_guest_enquiries(db, user):
    if user.role=='student' and user.email_verified:
        for e in db.scalars(select(Enquiry).where(Enquiry.student_id.is_(None),Enquiry.email==user.email.lower())).all():
            e.student_id=user.id
        db.commit()

def _send_verification(to, raw_token):
    if not SMTP_HOST or not SMTP_FROM:raise HTTPException(503,'Student registration is temporarily unavailable; email service is not configured')
    msg=EmailMessage()
    msg['Subject']='Verify your Accom by Emlen student account'
    msg['From']=SMTP_FROM
    msg['To']=to
    msg.set_content(f'Verify your Accom student account with this link: {PUBLIC_SITE_URL}/verify-email?token={quote(raw_token)}\n\nThis link expires in 30 minutes.')
    port=int(os.getenv('SMTP_PORT','587'))
    with smtplib.SMTP(SMTP_HOST,port,timeout=12) as client:
        client.starttls()
        if os.getenv('SMTP_USER'):
            client.login(os.getenv('SMTP_USER'),os.getenv('SMTP_PASSWORD',''))
        client.send_message(msg)

@app.get('/api/health')
def health():
    """Liveness only; use /api/health/ready to check dependent services."""
    return {'status':'ok'}


@lru_cache(maxsize=1)
def _migration_heads() -> set[str]:
    config = AlembicConfig(str(Path(__file__).resolve().parent / 'alembic.ini'))
    return set(ScriptDirectory.from_config(config).get_heads())


@app.get('/api/health/ready')
def readiness():
    """Check DB access, Alembic head and private media storage before routing traffic."""
    try:
        with SessionLocal() as db:
            db.execute(text('SELECT 1'))
            revisions = set(
                db.execute(text('SELECT version_num FROM alembic_version')).scalars()
            )
            if not revisions or revisions != _migration_heads():
                raise ValueError('Database schema differs from deployed revision')
            reset=db.scalar(select(Audit.reference).where(Audit.event==_RESET_EVENT).limit(1)) if APP_ENVIRONMENT=='production' else None
        # The media bucket can be created on the first upload; test object-store
        # connectivity without changing or creating user data in a health check.
        _s3().list_buckets()
    except Exception:
        # Never put database URLs, bucket names, provider errors or secrets in replies.
        raise HTTPException(status_code=503, detail='Service unavailable') from None
    return {'status':'ready',**({'listing_reset':reset} if reset else {})}

@app.post('/api/auth/register',status_code=201)
def register(data:Registration,request:Request,db:Session=Depends(get_db)):
    _throttle(db,request,'register',5,60)
    if len(data.password)<12:raise HTTPException(422,'Password must have at least 12 characters')
    if db.scalar(select(User).where(User.email==data.email.lower())):raise HTTPException(409,'Email already registered')
    username=clean_username(data.username)
    if username and db.scalar(select(User).where(User.username==username)):
        raise HTTPException(409,'Username already taken')
    dev_skip=(APP_ENVIRONMENT!='production' and os.getenv('DEV_AUTO_VERIFY_EMAIL')=='1')
    if not dev_skip and (not SMTP_HOST or not SMTP_FROM):raise HTTPException(503,'Email verification must be configured before student sign-up')
    u=User(name=data.name,email=data.email.lower(),username=username,password_hash=ph.hash(data.password),role='student',email_verified=dev_skip)
    db.add(u);db.flush()
    if dev_skip:
        _claim_guest_enquiries(db,u);db.commit();db.refresh(u)
        return {'token':token(u),'user':user_json(u),'verification_required':False}
    raw=secrets.token_urlsafe(36)
    db.add(EmailVerification(user_id=u.id,token_hash=hashlib.sha256(raw.encode()).hexdigest(),expires_at=datetime.now(timezone.utc)+timedelta(minutes=30)))
    db.commit()
    try:_send_verification(u.email,raw)
    except Exception:
        # Keep unverified, make email service failure visible without exposing token.
        raise HTTPException(503,'Could not send verification email; contact support')
    return {'verification_required':True,'message':'Check your email to verify your account.'}

class VerifyEmailInput(BaseModel):
    token: str = Field(min_length=30,max_length=200)

@app.post('/api/auth/verify-email')
def verify_email(data:VerifyEmailInput,db:Session=Depends(get_db)):
    row=db.scalar(select(EmailVerification).where(EmailVerification.token_hash==hashlib.sha256(data.token.encode()).hexdigest()))
    if not row:raise HTTPException(400,'Link invalid or already used')
    expires=row.expires_at.replace(tzinfo=timezone.utc) if row.expires_at.tzinfo is None else row.expires_at
    if expires<datetime.now(timezone.utc):raise HTTPException(400,'Verification link expired')
    u=db.get(User,row.user_id)
    if not u:raise HTTPException(404,'Account not found')
    u.email_verified=True;db.delete(row);_claim_guest_enquiries(db,u);db.commit();return {'verified':True}

@app.post('/api/auth/login')
def login(data:Credentials,request:Request,db:Session=Depends(get_db)):
    _throttle(db,request,'login',10,15)
    login_id=(data.identifier or data.email or '').strip().lower()
    if not login_id:raise HTTPException(422,'Enter your email or username')
    if '@' in login_id:
        u=db.scalar(select(User).where(User.email==login_id))
    else:
        u=db.scalar(select(User).where(User.username==login_id))
    if not u or not u.active or (u.email==DEMO_ADMIN_EMAIL and not local_demo_enabled()):
        raise HTTPException(401,'Incorrect credentials')
    try:ph.verify(u.password_hash,data.password)
    except Exception:raise HTTPException(401,'Incorrect credentials')
    if u.role=='student' and not u.email_verified:raise HTTPException(403,'Verify your email before signing in')
    _claim_guest_enquiries(db,u)
    return {'token':token(u),'user':user_json(u)}

class PasswordChange(BaseModel):
    current_password:str
    new_password:str=Field(min_length=12,max_length=128)
@app.post('/api/auth/change-password')
def change_password(data:PasswordChange,user:User=Depends(require_user),db:Session=Depends(get_db)):
    try:ph.verify(user.password_hash,data.current_password)
    except Exception:raise HTTPException(403,'Current password incorrect')
    user.password_hash=ph.hash(data.new_password);user.auth_version+=1
    db.commit();return {'changed':True,'sessions_revoked':True}

@app.get('/api/me')
def me(user:User=Depends(require_user)):return user_json(user)

@app.get('/api/properties')
def properties(q:str='',city:str='',university:str='',room_type:str='',max_price:float|None=Query(default=None,ge=0),db:Session=Depends(get_db)):
    result=[]
    for p in _catalogue_rows(db):
        if q and not any(q.casefold() in (getattr(p,key) or '').casefold() for key in ('name','city','university')):continue
        if city and city.casefold() not in p.city.casefold():continue
        if university and university.casefold() not in (p.university or '').casefold():continue
        rooms=[r for r in p.rooms if r.active and r.availability=='available']
        if room_type or max_price is not None:
            matching=[r for r in rooms if (not room_type or r.room_type.lower()==room_type.lower())
                      and (max_price is None or (r.price is not None and r.price<=Decimal(str(max_price))
                      and (not r.rate_checked_at or r.rate_checked_at>=date.today()-timedelta(days=30))))]
            if not matching:continue
        result.append(prop_json(p))
    return result

def _catalogue_rows(db):
    rows=db.scalars(select(Property).where(Property.published.is_(True),Property.archived.is_(False))).all()
    return sorted((v for p in rows if not (v:=published_property(p)).is_demo),key=lambda p:p.name.casefold())

def _archive_item(p):
    data=prop_json(p)
    data['room_types']=sorted({r.room_type for r in _public_rooms(p) if r.room_type})
    data['highlights']=list(p.highlights or [])
    data['bills_included']=any(str(v).strip().lower() in ('bills included','all bills included','utility bills included') for v in [*(p.highlights or []),*(p.amenities or [])])
    return data

@app.get('/listings',response_class=HTMLResponse)
@app.get('/listings/{slug}',response_class=HTMLResponse)
def public_archive(slug:str|None=None,db:Session=Depends(get_db)):
    records=_catalogue_rows(db)
    city_map={}
    for p in records:
        key=city_slug(p.city)
        if key:city_map.setdefault(key,p.city)
    city=city_map.get(slug) if slug else None
    if slug and not city:return _redirect_or_404(db,'/listings/'+slug)
    selected=[p for p in records if not slug or city_slug(p.city)==slug]
    indexable=any(not p.noindex for p in selected)
    html=render_archive([_archive_item(p) for p in selected],sorted(city_map.items(),key=lambda item:item[1].lower()),PUBLIC_SITE_URL,city,indexable)
    return HTMLResponse(html,headers={'Cache-Control':'no-cache','X-Robots-Tag':'index, follow' if indexable else 'noindex, follow',
        'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' https: data:; base-uri 'none'; object-src 'none'; form-action 'self'; frame-ancestors 'self'"})

@app.get('/api/admin/cms/cities')
def catalogue_cities(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    rows=db.scalars(select(Property).where(Property.archived.is_(False),Property.is_demo.is_(False)).order_by(Property.city)).all()
    groups={}
    def count(city,kind):
        key=city_slug(city)
        if key:groups.setdefault(key,{'slug':key,'city':city,'published':0,'drafts':0})[kind]+=1
    for p in rows:
        if p.published:count(published_property(p).city,'published')
        if not p.published or p.published_version!=p.edit_version:count(p.city,'drafts')
    return sorted(groups.values(),key=lambda g:g['city'].casefold())

@app.get('/archive-assets/archive.js')
def archive_script():
    return Response((Path(__file__).with_name('cms_references')/'archive.js').read_text(encoding='utf-8'),media_type='application/javascript',headers={'Cache-Control':'no-cache','X-Content-Type-Options':'nosniff'})

@app.get('/api/properties/{slug}')
def public_property(slug:str,db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.slug==slug,Property.published.is_(True),Property.archived.is_(False)))
    if not p or published_property(p).is_demo:raise HTTPException(404,'Listing not found')
    return prop_json(p,True)

@app.post('/api/enquiries',status_code=201)
def create_enquiry(data:EnquiryInput,request:Request,creds:HTTPAuthorizationCredentials | None=Depends(auth_scheme),db:Session=Depends(get_db)):
    _throttle(db,request,'enquiry',8,60)
    if not data.consent:raise HTTPException(422,'Contact consent is required')
    p=db.get(Property,data.property_id)
    if not p or not p.published or p.archived or published_property(p).is_demo:raise HTTPException(404,'Listing not found')
    if data.room_id and not any(r.id==data.room_id for r in published_property(p).rooms):raise HTTPException(422,'Room is not available on the published listing')
    student=None
    if creds and len(JWT_SECRET)>=32:
        try:
            claims=jwt.decode(creds.credentials,JWT_SECRET,algorithms=['HS256'])
            candidate=db.get(User,int(claims['sub']))
            if candidate and candidate.active and candidate.role=='student':
                if candidate.email!=data.email.lower():raise HTTPException(422,'Use your signed-in email address for portal tracking')
                student=candidate
        except HTTPException:raise
        except Exception:raise HTTPException(401,'Invalid or expired session')
    recent=datetime.now(timezone.utc)-timedelta(minutes=2)
    existing=db.scalar(select(Enquiry).where(Enquiry.email==data.email.lower(),Enquiry.property_id==p.id,Enquiry.room_id==data.room_id,Enquiry.message==data.message,Enquiry.created_at>=recent).order_by(Enquiry.id.desc()).limit(1))
    if existing:return {'id':existing.id,'status':existing.status,'message':'Enquiry already received; this is not a booking confirmation.'}
    e=Enquiry(property_id=p.id,room_id=data.room_id,student_id=student.id if student else None,name=data.name,email=data.email.lower(),phone=data.phone,university=data.university,move_in_date=data.move_in_date,message=data.message,consent_at=datetime.now(timezone.utc))
    db.add(e);db.commit();db.refresh(e)
    return {'id':e.id,'status':e.status,'message':'Enquiry received; this is not a booking confirmation.'}

@app.get('/api/me/overview')
def student_overview(user:User=Depends(require_user),db:Session=Depends(get_db)):
    if user.role!='student':raise HTTPException(403,'Student account required')
    saves=db.scalars(select(SavedProperty).where(SavedProperty.student_id==user.id)).all()
    enquiry_rows=db.scalars(select(Enquiry).where(Enquiry.student_id==user.id).order_by(Enquiry.created_at.desc())).all()
    cashback=[]
    if enquiry_rows:
        ids=[e.id for e in enquiry_rows]
        cashback=[{'enquiry_id':c.enquiry_id,'amount':float(c.amount) if c.amount is not None else None,'currency':c.currency,'status':c.status} for c in db.scalars(select(Cashback).where(Cashback.enquiry_id.in_(ids))).all()]
    return {'user':user_json(user),'saved':[prop_json(p) for s in saves if (p:=db.get(Property,s.property_id)) and p.published and not p.archived and not published_property(p).is_demo],'enquiries':[{'id':e.id,'property':db.get(Property,e.property_id).name,'status':e.status,'assigned_consultant':db.get(User,e.assigned_to_id).name if e.assigned_to_id and db.get(User,e.assigned_to_id) else None,'created_at':e.created_at.isoformat()} for e in enquiry_rows],'cashback':cashback}

@app.post('/api/me/saved/{property_id}',status_code=201)
def save_property(property_id:int,user:User=Depends(require_user),db:Session=Depends(get_db)):
    if user.role!='student':raise HTTPException(403,'Student account required')
    p=db.get(Property,property_id)
    if not p or not p.published or p.archived or published_property(p).is_demo:raise HTTPException(404,'Listing not found')
    if not db.scalar(select(SavedProperty).where(SavedProperty.student_id==user.id,SavedProperty.property_id==p.id)):
        db.add(SavedProperty(student_id=user.id,property_id=p.id));db.commit()
    return {'saved':True}

@app.delete('/api/me/saved/{property_id}')
def unsave_property(property_id:int,user:User=Depends(require_user),db:Session=Depends(get_db)):
    s=db.scalar(select(SavedProperty).where(SavedProperty.student_id==user.id,SavedProperty.property_id==property_id))
    if s:db.delete(s);db.commit()
    return {'saved':False}

@app.get('/api/admin/summary')
def summary(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return {'properties':db.scalar(select(func.count(Property.id))),'published':db.scalar(select(func.count(Property.id)).where(Property.published.is_(True))),'rooms':db.scalar(select(func.count(Room.id)).where(Room.active.is_(True))),'inactive_rooms':db.scalar(select(func.count(Room.id)).where(Room.active.is_(False))),'enquiries':db.scalar(select(func.count(Enquiry.id))),'new_enquiries':db.scalar(select(func.count(Enquiry.id)).where(Enquiry.status=='new'))}

@app.get('/api/admin/properties')
def admin_properties(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [prop_json(p,True,staff=True) for p in db.scalars(select(Property).order_by(Property.id.desc())).all()]

def _serialize_data(model):
    return model.model_dump(mode='json',exclude={'edit_version','parent_edit_version','room_price_updates'})

def _as_db(model):
    data=model.model_dump(exclude={'edit_version','parent_edit_version','room_price_updates'})
    if isinstance(model,PropertyInput):
        data['offers']=[o.model_dump(mode='json',exclude_none=True) for o in model.offers]
        for key in ('policies','payment_policies','faq','landmarks'):
            data[key]=[o.model_dump(exclude_none=True) for o in getattr(model,key)]
    if isinstance(model,RoomInput):data['tenancies']=[t.model_dump(mode='json') for t in model.tenancies]
    return data


# These are safe, site-wide headings and CTA labels, never property facts,
# pricing, verification claims, or property-specific descriptions.
SHARED_COPY_KEYS={
    'hero.room_cta','hero.enquiry_cta','overview.title','about.room_guide_title',
    'about.rooms_cta_label','tours.title','amenities.title','rooms.title',
    'rules.title','payments.title','floorplan.title','floorplan.card_title',
    'floorplan.cta_label','neighbourhood.title','neighbourhood.cta_label',
    'faqs.title','location.title','location.cta_label','reviews.title',
}

class CmsDefaultsInput(BaseModel):
    version:int=Field(ge=0)
    static_sections:list[str]=Field(default_factory=list,max_length=16)
    shared_copy:dict[str,str]=Field(default_factory=dict)
    section_order:list[str]|None=None

    @field_validator('section_order')
    @classmethod
    def check_layout(cls,value):return validate_layout(value) if value is not None else None

    @field_validator('static_sections')
    @classmethod
    def validate_sections(cls,value):
        allowed={key for key,_ in SECTIONS}
        if len(set(value))!=len(value) or not set(value)<=allowed:
            raise ValueError('Invalid or duplicate sections')
        return value

    @field_validator('shared_copy')
    @classmethod
    def validate_shared_copy(cls,value):
        if not set(value)<=SHARED_COPY_KEYS:
            raise ValueError('Only approved shared headings and action labels may be configured')
        if any(not v.strip() or len(v)>120 for v in value.values()):
            raise ValueError('Shared labels must contain 1–120 characters')
        return valid_overrides(value)

def _cms_defaults(db):
    record=db.get(CmsDefaults,1)
    return {'version':record.version if record else 0,
            'static_sections':list(record.static_sections) if record else [],
            'shared_copy':dict(record.shared_copy) if record else {},
            'section_order':list(record.section_order or NATIVE_LAYOUT_ORDER) if record else list(NATIVE_LAYOUT_ORDER)}

@app.get('/api/admin/cms/defaults')
def get_cms_defaults(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return {**_cms_defaults(db),
            'sections':[{'id':key,'title':title} for key,title in SECTIONS],
            'shared_fields':[{'key':key,'section':FIELD_BY_KEY[key][0],
                             'label':FIELD_BY_KEY[key][2]} for key in sorted(SHARED_COPY_KEYS)]}

@app.patch('/api/admin/cms/defaults')
def save_cms_defaults(data:CmsDefaultsInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    record=db.get(CmsDefaults,1)
    payload={'static_sections':data.static_sections,'shared_copy':data.shared_copy,'section_order':data.section_order if data.section_order is not None else _cms_defaults(db)['section_order'],'version':data.version+1}
    if record is None and data.version==0:
        db.add(CmsDefaults(id=1,**payload))
    else:
        changed=db.execute(update(CmsDefaults).where(CmsDefaults.id==1,CmsDefaults.version==data.version).values(**payload))
        if not changed.rowcount:raise HTTPException(409,'Defaults changed. Reload before saving.')
    # Refresh linked drafts only; their approved public snapshots remain unchanged.
    for binding in db.scalars(select(SharedBinding).order_by(SharedBinding.property_id)).all():
        if not set(binding.keys)<=set(data.shared_copy):
            raise HTTPException(409,'Unlink shared fields before removing their defaults')
        p=db.scalar(select(Property).where(Property.id==binding.property_id).with_for_update())
        if p is None or p.archived:continue
        next_copy={**(p.content_overrides or {}),**{key:data.shared_copy[key] for key in binding.keys}}
        if next_copy!=p.content_overrides:
            p.content_overrides=next_copy;p.edit_version+=1
    log(db,user,'cms.defaults.update','1')
    try:db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,'Defaults changed. Reload before saving.')
    return get_cms_defaults(user,db)


class SharedBindingInput(BaseModel):
    edit_version:int=Field(ge=1)
    defaults_version:int=Field(ge=0)
    keys:list[str]=Field(default_factory=list,max_length=19)

@app.get('/api/admin/cms/shared-usage')
def shared_usage(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    bindings={b.property_id:b.keys for b in db.scalars(select(SharedBinding)).all()}
    return [{'id':p.id,'name':p.name,'edit_version':p.edit_version,'published':p.published,'keys':bindings.get(p.id,[])}
            for p in db.scalars(select(Property).where(Property.archived.is_(False)).order_by(Property.name)).all()]

@app.patch('/api/admin/cms/shared-usage/{id}')
def update_shared_binding(id:int,data:SharedBindingInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    config=db.scalar(select(CmsDefaults).where(CmsDefaults.id==1).with_for_update())
    defaults=config.shared_copy if config else {}
    if (config.version if config else 0)!=data.defaults_version:raise HTTPException(409,'Shared content changed. Reload before linking.')
    if len(set(data.keys))!=len(data.keys) or not set(data.keys)<=set(defaults):raise HTTPException(422,'Choose configured shared fields')
    p=db.scalar(select(Property).where(Property.id==id).with_for_update())
    if not p or p.archived:raise HTTPException(404,'Property not found')
    if p.edit_version!=data.edit_version:raise HTTPException(409,'Property changed. Reload before linking.')
    binding=db.get(SharedBinding,id)
    if data.keys:
        if binding:binding.keys=sorted(data.keys)
        else:db.add(SharedBinding(property_id=id,keys=sorted(data.keys)))
        p.content_overrides={**(p.content_overrides or {}),**{k:defaults[k] for k in data.keys}}
    elif binding:db.delete(binding)
    p.edit_version+=1
    log(db,user,'cms.shared.link',str(id));db.commit()
    return {'id':p.id,'name':p.name,'edit_version':p.edit_version,'published':p.published,'keys':sorted(data.keys)}

REFERENCE_LAYOUTS={
    'property':{'filename':'property-reference-20261129.html','name':'Listing Page 2','source_sha':'7f0e9f5e6841806325487f4a814de5d13e36dae6',
                'sections':['Gallery','Property identity','About','Offers','Amenities','Location','Ambassadors','Rooms','House rules','Payment & fees','FAQs','Reviews','Similar properties','Enquiry rail']},
    'archive':{'filename':'archive-latest.html','name':'Listing Archive','source_sha':'55bb3fbfd70ec41ab764549649fb5f6b20e0cee5',
               'sections':['Hero','Search and filters','Property cards','Guidance rail','Comparison controls']},
}
REFERENCE_CSP="default-src 'none'; img-src data: https:; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; form-action 'none'; base-uri 'none'; object-src 'none'; frame-src 'none'; script-src 'none'"

@app.get('/api/template-assets/listing2/{index}')
def approved_listing2_photo(index:int):
    try:raw=listing2_photo(index)
    except (ValueError,IndexError):raise HTTPException(404,'Template photo not found')
    return Response(raw,media_type='image/webp',headers={'Cache-Control':'public,max-age=3600','X-Content-Type-Options':'nosniff'})

@app.get('/api/admin/cms/reference-layouts')
def reference_layouts(_:User=Depends(require_admin)):
    return [{'id':key,'name':item['name'],'source_sha':item['source_sha'],'sections':item['sections']}
            for key,item in REFERENCE_LAYOUTS.items()]

@app.get('/api/admin/cms/reference-layouts/{kind}',response_class=HTMLResponse)
def reference_layout(kind:str,_:User=Depends(require_admin)):
    if kind not in REFERENCE_LAYOUTS:raise HTTPException(404,'Unknown reference layout')
    item=REFERENCE_LAYOUTS[kind]
    source=Path(__file__).with_name('cms_references')/item['filename']
    soup=BeautifulSoup(source.read_text(encoding='utf-8'),'html.parser')
    for node in soup.select('script,iframe,object,embed,base,meta[http-equiv]'):node.decompose()
    for node in soup.find_all(True):
        for attr in list(node.attrs):
            if attr.lower().startswith('on') or attr in ('action','formaction','srcdoc','target'):
                node.attrs.pop(attr,None)
        if node.name=='a' and not str(node.get('href','')).startswith('#'):
            node.attrs.pop('href',None)
    if soup.head:
        policy=soup.new_tag('meta',attrs={'http-equiv':'Content-Security-Policy','content':REFERENCE_CSP})
        soup.head.insert(0,policy)
    return HTMLResponse(str(soup),headers={'Cache-Control':'no-store','X-Robots-Tag':'noindex, nofollow','Content-Security-Policy':REFERENCE_CSP+'; sandbox'})

class NewPropertyDraft(BaseModel):
    name: str = Field(min_length=3, max_length=220)
    use_listing2_template: bool = False
    clean_start: bool = False
    copy_layout_id: int | None = Field(default=None,ge=1)

@app.post('/api/admin/properties/draft',status_code=201)
def create_property_draft(data:NewPropertyDraft,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    """Create an unpublished property page with only a name."""
    name=data.name.strip()
    if len(name)<3:raise HTTPException(422,'Page name must contain at least 3 characters')
    base=slugify(name)
    if not base:raise HTTPException(422,'Enter a valid page name')
    candidate=base
    suffix=2
    while db.scalar(select(Property.id).where(Property.slug==candidate)):
        candidate=base[:213]+'-'+str(suffix)
        suffix+=1
        if suffix>9999:raise HTTPException(409,'Too many pages with this name')
    config=_cms_defaults(db)
    page=Property(name=name,slug=candidate,city='',country='United Kingdom',
                  description='',published=False,archived=False,noindex=True,
                  static_sections=config['static_sections'],content_overrides=config['shared_copy'],section_order=config['section_order'])
    if data.clean_start or data.copy_layout_id:
        page.content_overrides={**(page.content_overrides or {}),'listing.clean_start':'1'}
        page.static_sections=[]
        if data.copy_layout_id:
            source=db.get(Property,data.copy_layout_id)
            if not source:raise HTTPException(404,'Source listing not found')
            page.section_order=list(source.section_order or NATIVE_LAYOUT_ORDER)
            page.visual_styles=dict(source.visual_styles or {})
            page.content_overrides={**page.content_overrides,**{k:v for k,v in (source.content_overrides or {}).items() if k in SHARED_COPY_KEYS}}
    elif data.use_listing2_template:
        page.name='iQ Kingston'
        for key,value in listing2_sample().items():setattr(page,key,{**(page.content_overrides or {}),**value} if key=='content_overrides' else value)
        page.is_demo=True
    db.add(page);db.flush()
    if data.use_listing2_template and not data.clean_start and not data.copy_layout_id:
        for sample in listing2_room_samples():
            db.add(Room(property_id=page.id,**_as_db(RoomInput(**sample))))
    log(db,user,'property.draft.create',str(page.id));db.commit();db.refresh(page)
    return prop_json(page,True,staff=True)

class BulkListingInput(BaseModel):
    csv_text:str=Field(min_length=1,max_length=200000)
    copy_layout_id:int|None=Field(default=None,ge=1)
    preview:bool=True

@app.post('/api/admin/properties/bulk-draft')
def bulk_property_drafts(data:BulkListingInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    """Validate an entire batch before writing; no existing listing is modified."""
    columns={'name':220,'city':120,'country':90,'address':500,'postcode':30,'university':180,'description':10000,'slug':220,'seo_title':250,'meta_description':400}
    try:
        reader=csv.DictReader(io.StringIO(data.csv_text.lstrip('\ufeff')),strict=True)
        if not reader.fieldnames:raise HTTPException(422,'CSV must contain a header row')
        names=[h.strip().lower() for h in reader.fieldnames]
        if len(names)!=len(set(names)) or not {'name','city'}<=set(names) or not set(names)<=set(columns):
            raise HTTPException(422,'Use unique supported column names, including name and city')
        reader.fieldnames=names
        rows=[]
        for raw in reader:
            if None in raw or any(v is None for v in raw.values()):raise HTTPException(422,f'CSV row {reader.line_num}: column count does not match header')
            values={k:v.strip() for k,v in raw.items()}
            if not any(values.values()):continue
            rows.append((reader.line_num,values))
            if len(rows)>100:raise HTTPException(422,'Import a maximum of 100 listings per batch')
    except csv.Error as exc:raise HTTPException(422,'Invalid CSV: '+str(exc))
    if not rows:raise HTTPException(422,'Add at least one property row')
    source=db.get(Property,data.copy_layout_id) if data.copy_layout_id else None
    if data.copy_layout_id and not source:raise HTTPException(404,'Source listing not found')
    existing=db.execute(select(Property.name,Property.city,Property.country,Property.slug)).all()
    used={r.slug for r in existing}
    identities={(r.name.strip().casefold(),r.city.strip().casefold(),r.country.strip().casefold()) for r in existing}
    config=_cms_defaults(db)
    prepared=[]
    for line,values in rows:
        def invalid(message):raise HTTPException(422,f'CSV row {line}: {message}')
        for key,value in values.items():
            if len(value)>columns[key]:invalid(key+' is too long')
        name=values['name'];city=values['city'];country=values.get('country') or 'United Kingdom'
        if len(name)<3 or len(city)<2:invalid('Property name and city are required')
        identity=(name.casefold(),city.casefold(),country.casefold())
        if identity in identities:invalid('This property already exists or is duplicated in this batch')
        identities.add(identity)
        explicit=values.get('slug','')
        base=slugify(explicit or (name+' '+city))[:220].strip('-')
        if not base:invalid('Invalid URL slug')
        candidate=base
        if explicit and candidate in used:invalid('URL slug already exists')
        suffix=2
        while candidate in used:
            candidate=base[:213]+'-'+str(suffix);suffix+=1
        used.add(candidate)
        prepared.append({**{k:v for k,v in values.items() if k not in ('slug','country')},'country':country,'slug':candidate})
    if data.preview:return {'count':len(prepared),'rows':prepared,'created':False}
    result=[]
    try:
        for values in prepared:
            copy={**config['shared_copy'],'listing.clean_start':'1'}
            if source:copy.update({k:v for k,v in (source.content_overrides or {}).items() if k in SHARED_COPY_KEYS})
            page=Property(**values,content_overrides=copy,visual_styles=dict(source.visual_styles or {}) if source else {},
                          section_order=list(source.section_order or NATIVE_LAYOUT_ORDER) if source else list(config['section_order']),
                          static_sections=[],published=False,archived=False,is_demo=False,noindex=True)
            db.add(page);db.flush()
            log(db,user,'property.draft.create',str(page.id))
            result.append({'id':page.id,'name':page.name,'city':page.city,'slug':page.slug})
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,'A listing changed during import. Validate the batch again.')
    return {'count':len(result),'rows':result,'created':True}

@app.post('/api/admin/properties',status_code=201)
def add_property(data:PropertyInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    if data.room_price_updates:raise HTTPException(422,'Create the listing and room records before updating linked prices')
    if data.published:raise HTTPException(422,'Save a draft, add rooms, then publish after completing the checklist')
    d=_as_db(data);d['slug']=slugify(d['slug'] or d['name'])
    if not d['slug']:raise HTTPException(422,'Invalid slug')
    if db.scalar(select(Property).where(Property.slug==d['slug'])):raise HTTPException(409,'Slug already in use')
    config=_cms_defaults(db)
    if 'static_sections' not in data.model_fields_set:d['static_sections']=config['static_sections']
    if 'section_order' not in data.model_fields_set:d['section_order']=config['section_order']
    d['content_overrides']={**config['shared_copy'],**d['content_overrides']}
    p=Property(**d);db.add(p);db.flush();log(db,user,'property.create',str(p.id));db.commit();db.refresh(p)
    return prop_json(p,True,staff=True)

@app.patch('/api/admin/properties/{id}')
def update_property(id:int,data:PropertyInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Listing not found')
    if p.archived:raise HTTPException(409,'Restore the property before editing')
    if user.role!='admin' and (p.published or data.published):raise HTTPException(403,'An admin must review published listings')
    if data.edit_version is None:raise HTTPException(428,'Refresh listing: edit_version is required')
    d=_as_db(data);d['slug']=slugify(d['slug'] or d['name'])
    if not d['slug']:raise HTTPException(422,'Invalid slug')
    if db.scalar(select(Property).where(Property.slug==d['slug'],Property.id!=id)):raise HTTPException(409,'Slug already in use')
    if not p.published and data.published:raise HTTPException(422,'Use Publish after completing the listing checklist')
    if p.published and (d['slug']!=p.slug or d['is_demo']):raise HTTPException(409,'Archive the property before changing its public URL or converting it to a demo')
    d['published']=p.published
    binding=db.get(SharedBinding,id)
    if binding:
        for key in binding.keys:
            if (d['content_overrides'] or {}).get(key)!=(p.content_overrides or {}).get(key):
                raise HTTPException(409,'Unlink this shared field in Shared Content before editing it locally: '+key)
    for key in ('payment_policies','ambassadors','section_order'):
        if key not in data.model_fields_set:d.pop(key,None)
    locked=set(p.static_sections or []) & set(d.get('static_sections',[]))
    for section,key in (('payments','payment_policies'),('ambassadors','ambassadors')):
        if section in locked and key in d and d[key]!=getattr(p,key):raise HTTPException(409,'Unlock '+section+' before editing')
    if 'visual_styles' not in data.model_fields_set:d.pop('visual_styles',None)
    if 'custom_layers' not in data.model_fields_set:d.pop('custom_layers',None)
    if 'custom_layers' in d:
        locked=set(p.static_sections or []) & set(d.get('static_sections',[]))
        before=[b for b in (p.custom_layers or []) if b['section'] in locked]
        after=[b for b in d['custom_layers'] if b['section'] in locked]
        if before!=after:raise HTTPException(409,'Unlock the section before changing its custom layers')
    previous_static=set(p.static_sections or [])
    d['edit_version']=data.edit_version+1
    updated=db.execute(update(Property).where(Property.id==id,Property.edit_version==data.edit_version).values(**d))
    if not updated.rowcount:db.rollback();raise HTTPException(409,'This page was changed by another user. Reload before saving.')
    if data.room_price_updates:
        if 'rooms' in previous_static & set(data.static_sections):
            db.rollback();raise HTTPException(409,'Unlock rooms before editing prices')
        seen=set()
        for entry in data.room_price_updates:
            if entry.id in seen:
                db.rollback();raise HTTPException(422,'Duplicate room price update')
            seen.add(entry.id)
            changed=db.execute(update(Room).where(Room.id==entry.id,Room.property_id==id,Room.edit_version==entry.edit_version).values(price=entry.price,edit_version=entry.edit_version+1))
            if not changed.rowcount:
                db.rollback();raise HTTPException(409,'Room changed or does not belong to this listing. Reload before saving.')
            log(db,user,'room.price.update',str(entry.id))
    log(db,user,'property.update',str(id));db.commit();db.expire_all()
    return prop_json(db.get(Property,id),True,staff=True)

@app.post('/api/admin/properties/{id}/rooms',status_code=201)
def add_room(id:int,data:RoomInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(Property,id)
    if not p or p.archived:raise HTTPException(404,'Listing not found')
    if 'rooms' in (p.static_sections or []):raise HTTPException(409,'Unlock Rooms & pricing before adding rooms')
    if p.published and user.role!='admin':raise HTTPException(403,'Only administrators can edit published rooms')
    if data.parent_edit_version is None:raise HTTPException(428,'Refresh page: parent_edit_version required')
    changed=db.execute(update(Property).where(Property.id==id,Property.edit_version==data.parent_edit_version).values(edit_version=data.parent_edit_version+1))
    if not changed.rowcount:db.rollback();raise HTTPException(409,'Listing was changed. Reload the page before adding a room.')
    d=_as_db(data)
    r=Room(property_id=id,**d);db.add(r);db.flush();log(db,user,'room.create',str(r.id));db.commit();return room_json(r)

@app.patch('/api/admin/rooms/{id}')
def update_room(id:int,data:RoomInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    r=db.get(Room,id)
    if not r:raise HTTPException(404,'Room not found')
    p=db.get(Property,r.property_id)
    if p.archived:raise HTTPException(403,'Restore the property before editing rooms')
    if 'rooms' in (p.static_sections or []):raise HTTPException(409,'Unlock Rooms & pricing before editing rooms')
    if p.published and user.role!='admin':raise HTTPException(403,'Only administrators can edit published rooms')
    if data.edit_version is None or data.parent_edit_version is None:raise HTTPException(428,'Refresh page: edit versions required')
    changed_parent=db.execute(update(Property).where(Property.id==p.id,Property.edit_version==data.parent_edit_version).values(edit_version=data.parent_edit_version+1))
    if not changed_parent.rowcount:db.rollback();raise HTTPException(409,'Listing changed. Reload before saving room.')
    d=_as_db(data);d['edit_version']=data.edit_version+1
    changed=db.execute(update(Room).where(Room.id==id,Room.edit_version==data.edit_version).values(**d))
    if not changed.rowcount:db.rollback();raise HTTPException(409,'Another editor modified this room. Reload before saving.')
    log(db,user,'room.update',str(id));db.commit();db.expire_all();return room_json(db.get(Room,id))

@app.post('/api/admin/properties/{id}/publish')
def publish_property(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.id==id).with_for_update())
    if not p or p.archived:raise HTTPException(404,'Page not found')
    _require_publish_ready(p,db)
    p.published=True;p.edit_version+=1;p.verified_at=datetime.now(timezone.utc)
    p.published_snapshot=capture_property_snapshot(p);p.published_version=p.edit_version
    log(db,user,'property.publish',str(id));db.commit();return prop_json(p,True,staff=True)

@app.post('/api/admin/properties/{id}/archive')
def archive_property(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    p.archived=True;p.published=False;p.edit_version+=1
    p.published_snapshot=None;p.published_version=None
    log(db,user,'property.archive',str(id));db.commit();return prop_json(p,True,staff=True)

@app.post('/api/admin/properties/{id}/restore')
def restore_property(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    if not p.archived:raise HTTPException(409,'Only archived properties can be restored')
    p.archived=False;p.published=False;p.edit_version+=1
    p.published_snapshot=None;p.published_version=None
    log(db,user,'property.restore',str(id));db.commit();return prop_json(p,True,staff=True)

_RESET_EVENT='cms.listing_draft_reset.20261129'
_RESET_CUTOFF=datetime(2026,11,29,13,45,tzinfo=timezone.utc)

def _delete_unlinked_property(db,p,user):
    room_ids=select(Room.id).where(Room.property_id==p.id)
    linked=db.scalar(select(Enquiry.id).where(or_(Enquiry.property_id==p.id,Enquiry.room_id.in_(room_ids))).limit(1))
    saved=db.scalar(select(SavedProperty.id).where(SavedProperty.property_id==p.id).limit(1))
    if linked or saved:raise HTTPException(409,'This listing has enquiries or student saves. Archive it to preserve those records.')
    # Delete dependent rows before the parent, including production FK constraints.
    binding=db.get(SharedBinding,p.id)
    if binding:db.delete(binding);db.flush()
    log(db,user,'property.delete',str(p.id))
    db.delete(p)
    db.flush()

def _reset_old_listing_drafts():
    """One-time authorized cleanup of the two existing test drafts shown in the dashboard.
    Match exact slugs, unpublished state and pre-request timestamp; never delete live or linked records.
    The audit marker and deletes commit atomically and prevent repeat cleanup on restart.
    """
    with SessionLocal() as db:
        admin=db.scalar(select(User).where(User.email==ADMIN_EMAIL.lower(),User.role=='admin').with_for_update())
        if not admin:return
        if db.scalar(select(Audit.id).where(Audit.event==_RESET_EVENT).limit(1)):return
        rows=db.scalars(select(Property).where(Property.slug.in_(['page-1','page-2']),Property.published.is_(False),Property.updated_at<=_RESET_CUTOFF).with_for_update()).all()
        removed=0
        skipped=0
        for p in rows:
            try:
                with db.begin_nested():_delete_unlinked_property(db,p,admin)
                removed+=1
            except (HTTPException,IntegrityError):skipped+=1
        log(db,admin,_RESET_EVENT,f'removed={removed};skipped={skipped}')
        db.commit()


_SOUTHALL_REFERENCE_EVENT='cms.southall_reference_draft.20261129'

def _create_southall_reference_draft():
    """One-time, explicitly requested private rendering fixture on the Accom dashboard.
    Never overwrite a record, publish, recreate a deleted draft, or enable demo login.
    """
    if APP_ENVIRONMENT!='production' or PUBLIC_SITE_URL!='https://dashboard.skillsalazar.com':
        return
    source=''
    photos=[
        'https://andsoul.com/cache/image/xlarge/2026/03/2639f1f72b5b023428a9118239acc579.png',
        'https://andsoul.com/cache/image/xlarge/2025/11/42add3929f244f09f3c7eae2f2137070.jpg',
        'https://andsoul.com/cache/image/xlarge/2026/03/592b77fb6fbaa72ba3643aa7019e7629.png',
        'https://andsoul.com/cache/image/xlarge/2025/11/8e53af1d3f2ab4e8db88a2e3def96b27.png',
        'https://andsoul.com/cache/image/xlarge/2026/06/31d843c1e19da045654afbf8832b870b.png',
    ]
    # Rates and dates are captured reference values, NOT available offers.
    rooms=[
        ('Nomad','En suite','9–12 m²; compact private room, private bathroom, shared kitchen.',243,16,243,'2027-03-14','2027-04-22',None,'Shared kitchen','nomad'),
        ('Nook','Apartment','9–13 m²; private room, bathroom and kitchenette.',285,34,268,'2027-07-18','2027-08-26',None,'Private kitchenette','snug'),
        ('Cosy','Apartment','12–15 m²; private room with bathroom and kitchenette.',318,34,318,'2027-07-18','2027-08-26',None,'Private kitchenette','Cosy'),
        ('Spacious','Apartment','15–20 m²; larger private room and kitchenette.',329,34,329,'2027-07-18','2027-08-26',None,'Private kitchenette','spacious'),
        ('Deluxe','Apartment','25 m²; large private room with bathroom and kitchenette.',369,34,369,'2027-07-18','2027-08-26',25,'Private kitchenette','deluxe'),
    ]
    def pairs(rows):
        return [{'question':q,'answer':a,'popup':a+' Confirm the full terms with the accommodation provider before booking.'} for q,a in rows]
    amenities=[
        ('Daily breakfast','bills','Bills included','coffee'),('Wi-Fi','bills','Bills included','wifi'),
        ('Access to shared spaces','bills','Bills included','users'),('Events','bills','Bills included','clock'),
        ('Room maintenance','bills','Bills included','check'),('24/7 concierge','bills','Bills included','users'),
        ('Council tax','bills','Bills included','check'),
        ('Gym','special','Fitness & recreation','dumbbell'),('Wild spa','special','Fitness & recreation','check'),
        ('Sauna & ice baths','special','Fitness & recreation','check'),('Yoga & movement classes','special','Fitness & recreation','check'),
        ('Communal kitchen','common','Shared community','check'),('24/7 coworking space','common','Shared community','check'),
        ('On-site cafe','common','Shared community','coffee'),('Event spaces','common','Shared community','check'),
        ('Meeting rooms','common','Shared community','check'),('Regular events','common','Shared community','clock'),
        ('Artist-in-residence programme','common','Fitness & recreation','check'),('Recording & podcast studio','common','Fitness & recreation','check'),
        ('CCTV','common','Security','check'),('Fob access','common','Security','check'),
        ('24/7 security','common','Security','check'),('Pets not allowed','common','House rules','check'),
        ('Laundry facilities (paid)','common','Shared community','check'),
    ]
    with SessionLocal() as db:
        admin=db.scalar(select(User).where(User.email==ADMIN_EMAIL.lower(),User.role=='admin').with_for_update())
        if not admin:return
        if db.scalar(select(Audit.id).where(Audit.event==_SOUTHALL_REFERENCE_EVENT).limit(1)):return
        slug='southall-and-soul-reference-draft'
        existing=db.scalar(select(Property).where(Property.slug==slug))
        if existing:
            log(db,admin,_SOUTHALL_REFERENCE_EVENT,'skipped existing draft id='+str(existing.id))
            db.commit()
            return
        config=_cms_defaults(db)
        data=PropertyInput(
            name='Southall And Soul, London',slug=slug,city='London',country='United Kingdom',
            address='27 Uxbridge Rd, Hayes',postcode='UB4 0UG',university='Uxbridge College – Hayes Campus',
            description='A West London co-living residence between Hayes and Southall, with furnished private rooms, shared work and social spaces, fitness facilities and a wellness-focused community. Contact our team for current availability and booking terms.',
            highlights=['Bills included','Wellness & gym','Flexible tenancy','Coworking space','Daily breakfast'],
            highlight_descriptions=['Utilities and broadband are listed as included.','Gym, sauna, ice baths and movement classes.','Ask our team about available tenancy dates.','Shared workspaces and meeting rooms.','Breakfast is listed as included.'],
            amenities=[row[0] for row in amenities],
            content_overrides={**config['shared_copy'],'listing.clean_start':'1','amenities.meta':json.dumps([{'name':n,'category':cat,'group':grp,'icon':icon,'popup_only':i>=13} for i,(n,cat,grp,icon) in enumerate(amenities)])},
            gallery=[{'url':url,'alt':rooms[i][0]+' room – room photograph','category':'Rooms','layout':'large' if i==0 else 'regular'} for i,url in enumerate(photos)],
            policies=pairs([
                ('No Visa No Pay','Visa-related cancellation may be available subject to eligibility and supporting documents. Confirm the full terms with our team.'),
                ('No Place No Pay','Place-related cancellation may be available subject to eligibility. Ask our team to confirm the full terms.'),
                ('Delayed arrivals & travel restrictions','Contact the provider with supporting documents if travel restrictions affect arrival.'),
                ('Course cancellation or deferral','Contact the provider and supply updated university documentation.'),
                ('Room allocation','Room and location preferences may be requested, subject to allocation.'),
                ('Check-in guide','Check-in guidance is expected approximately 2–4 weeks before move-in; confirm with our team.'),
                ('Renewal & early check-in','Requests are subject to provider confirmation and availability.'),
                ('Guest policy','Confirm the full visitor policy before arranging guests.'),
                ('Smoking','No smoking inside the building.'),
                ('Minimum age','Residents must be at least 18 at move-in; confirm eligibility with our team.'),
                ('Student eligibility','Contact our team to confirm student eligibility and accommodation requirements.'),
            ]),
            payment_policies=pairs([
                ('Additional fees','Laundry: £2.50 per wash and £1.50 per dry, subject to confirmation.'),
                ('Booking deposit','Ask our team to confirm the booking deposit before making payment.'),
                ('Security deposit','The security deposit depends on the tenancy agreement. Ask our team to confirm the amount.'),
                ('Guarantor requirement','Ask our team to confirm guarantor requirements before booking.'),
                ('Payment in instalments','Ask our team about semester bookings and the available payment schedule.'),
                ('Payment method','Online payments and UK bank direct debit are listed; verify accepted methods.'),
            ]),
            offers=[{'title':'Check current offers','description':'Speak to the Accom by Emlen team about available offers and eligibility.','icon':'tag','more':False}],
            landmarks=[{'name':n,'detail':d,'category':'Universities & education'} for n,d in [
                ('Uxbridge College – Hayes Campus','1.0 mi'),('Regent College London – Southall','1.1 mi'),('Rosedale College','1.8 mi'),('Bishopshalt School','3.4 mi'),('Brunel University','3.9 mi'),('West Thames College','4.9 mi'),('University of West London – Brentford Campus','4.7 mi')]],
            faq=pairs([
                ('Am I expected to contribute time to the community?','Community participation is optional and residents are encouraged to take part in community life.'),
                ('Which room types are available?','Nomad, Nook, Cosy, Spacious and Deluxe are shown; current availability must be confirmed.'),
                ('Which facilities are included?','Wellness facilities, workspaces, utilities, Wi-Fi and breakfast are listed; confirm current inclusions with our team.'),
                ('Can I host events?','Confirm event-space booking and guest rules directly with the provider.'),
                ('Is dual occupancy available?','Ask the provider which room and agreement permit two occupants.'),
                ('How is accessibility supported?','Ask the provider about individual accessibility needs before booking.'),
                ('What is the minimum stay?','Ask our team about 16- and 34-week tenancy options and current minimum stays.'),
            ]),
            review_score=None,review_count=None,review_source_url='',
            seo_title='Southall And Soul, London | Accom by Emlen',
            meta_description='Explore Southall And Soul in Hayes, London, with private rooms, shared coworking and wellness amenities. Check room types and booking terms.',
            noindex=True,nofollow=True,is_demo=True,published=False,static_sections=[],section_order=config['section_order'],
        )
        page=Property(**_as_db(data));db.add(page);db.flush()
        for i,(name,typ,details,price,weeks,weekly,end_a,end_b,size,kitchen,route) in enumerate(rooms):
            room=RoomInput(name=name,room_type=typ,details=details,size_sqm=size,kitchen=kitchen,bathroom='Private bathroom',
                price=price,currency='GBP',price_period='week',availability='enquire',source_url=source,
                image_url=photos[i],image_alt=name+' room – room photograph',tenancies=[
                    {'weeks':weeks,'start':'2026-11-23','end':end_a,'weekly':weekly,'availability':'Confirm availability','illustrative':True},
                    {'weeks':weeks,'start':'2027-01-01','end':end_b,'weekly':weekly,'availability':'Confirm availability','illustrative':True},
                ])
            db.add(Room(property_id=page.id,**_as_db(room)))
        log(db,admin,_SOUTHALL_REFERENCE_EVENT,'created unpublished reference draft id='+str(page.id))
        db.commit()


_SOUTHALL_BRAND_EVENT='cms.southall_brand_cleanup.20261130'

def _clean_southall_reference_copy():
    """One-time correction of the specifically requested private reference draft.
    Preserve unrelated listings and any independently edited fields.
    """
    if APP_ENVIRONMENT!='production' or PUBLIC_SITE_URL!='https://dashboard.skillsalazar.com':return
    with SessionLocal() as db:
        admin=db.scalar(select(User).where(User.email==ADMIN_EMAIL.lower(),User.role=='admin').with_for_update())
        if not admin or db.scalar(select(Audit.id).where(Audit.event==_SOUTHALL_BRAND_EVENT).limit(1)):return
        p=db.scalar(select(Property).where(Property.slug=='southall-and-soul-reference-draft',Property.published.is_(False),Property.is_demo.is_(True)).with_for_update())
        if not p:return
        mapping={" (Amber classification)":"","Amber lists a conditional visa-related cancellation policy; eligibility and documentary requirements must be confirmed.":"Visa-related cancellation may be available subject to eligibility and supporting documents. Confirm the full terms with our team.","Amber lists a conditional place-related cancellation policy; full eligibility is not visible in the supplied capture.":"Place-related cancellation may be available subject to eligibility. Ask our team to confirm the full terms.","The Amber capture contains inconsistent eligibility statements; confirm directly with AndSoul.":"Contact our team to confirm student eligibility and accommodation requirements.","Amber reference lists a £500 booking deposit; not verified for Accom.":"Ask our team to confirm the booking deposit before making payment.","Reference voucher offer – unverified":"Check current offers","The Amber screenshot advertises a £500 voucher for a six-month stay. This is not an Accom offer and must not be published without approval.":"Speak to the Accom by Emlen team about available offers and eligibility.","Reference draft only; booking terms, availability and media rights require approval.":"Contact our team for current availability and booking terms.","Example tenancy dates from the supplied listing.":"Ask our team about available tenancy dates.","Reference only – confirm availability":"Confirm availability","The reference mentions guidance approximately 2–4 weeks before move-in.":"Check-in guidance is expected approximately 2–4 weeks before move-in; confirm with our team.","The reference mentions one month; actual deposit depends on the agreement.":"The security deposit depends on the tenancy agreement. Ask our team to confirm the amount.","Reference states guarantors are not accepted; confirm with the provider.":"Ask our team to confirm guarantor requirements before booking.","The reference mentions a single semester; exact payment schedule is not visible.":"Ask our team about semester bookings and the available payment schedule.","Residents must be at least 18 at move-in according to the reference.":"Residents must be at least 18 at move-in; confirm eligibility with our team.","The reference states participation is optional and members are encouraged to take part in community life.":"Community participation is optional and residents are encouraged to take part in community life.","The captured listing shows 16- and 34-week examples; confirm current minimum stays.":"Ask our team about 16- and 34-week tenancy options and current minimum stays.","The provider lists wellness facilities, workspaces, utilities, Wi-Fi and breakfast.":"Wellness facilities, workspaces, utilities, Wi-Fi and breakfast are listed; confirm current inclusions with our team.","as shown by the provider.":"subject to confirmation.","indicative provider image; reference only":"room photograph","indicative provider image":"room photograph"}
        def rewrite(value):
            if isinstance(value,str):
                for old,new in mapping.items():value=value.replace(old,new)
                return value
            if isinstance(value,list):return [rewrite(v) for v in value]
            if isinstance(value,dict):return {k:rewrite(v) for k,v in value.items()}
            return value
        changed=False
        for field in ('description','highlights','highlight_descriptions','amenities','policies','payment_policies','faq','offers','gallery','content_overrides'):
            old=getattr(p,field)
            new=rewrite(old)
            if old!=new:setattr(p,field,new);changed=True
        if 'amberstudent.com' in (p.review_source_url or '').lower():
            p.review_source_url='';p.review_score=None;p.review_count=None;changed=True
        for r in p.rooms:
            dirty=False
            if 'amberstudent.com' in (r.source_url or '').lower():
                r.source_url='';dirty=True
            for field in ('details','image_alt','tenancies'):
                old=getattr(r,field);new=rewrite(old)
                if old!=new:setattr(r,field,new);dirty=True
            if dirty:r.edit_version+=1;changed=True
        if changed:p.edit_version+=1
        log(db,admin,_SOUTHALL_BRAND_EVENT,'updated private draft id='+str(p.id))
        db.commit()

@app.delete('/api/admin/properties/{id}')
def delete_property(id:int,edit_version:int=Query(...,ge=1),user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    if p.edit_version!=edit_version:raise HTTPException(409,'Page changed. Refresh before deleting.')
    if p.published:raise HTTPException(409,'Archive the published listing before permanently deleting it.')
    try:
        _delete_unlinked_property(db,p,user)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,'This listing has linked records. Keep it archived instead.')
    return {'deleted':True,'id':id}

@app.get('/api/admin/properties/{id}/preview')
def preview_property(id:int,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Page not found')
    return prop_json(p,True,staff=True)

@app.get('/api/admin/enquiries')
def admin_enquiries(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [{'id':e.id,'property':db.get(Property,e.property_id).name,'property_id':e.property_id,'room_id':e.room_id,'student_id':e.student_id,'name':e.name,'email':e.email,'phone':e.phone,'university':e.university,'move_in_date':e.move_in_date.isoformat() if e.move_in_date else None,'message':e.message,'status':e.status,'assigned_to_id':e.assigned_to_id,'created_at':e.created_at.isoformat()} for e in db.scalars(select(Enquiry).order_by(Enquiry.id.desc())).all()]

@app.patch('/api/admin/enquiries/{id}')
def update_enquiry(id:int,data:EnquiryUpdate,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    e=db.get(Enquiry,id)
    if not e:raise HTTPException(404,'Enquiry not found')
    changes=data.model_fields_set
    if 'assigned_to_id' in changes:
        if data.assigned_to_id is None:e.assigned_to_id=None
        else:
            target=db.get(User,data.assigned_to_id)
            if not target or not target.active or target.role not in ('admin','editor'):raise HTTPException(422,'Assign only to active staff')
            e.assigned_to_id=target.id
    if data.status is not None:
        if data.status=='booked':
            if user.role!='admin' or not data.booking_reference.strip():
                raise HTTPException(403,'Admin confirmation and provider booking reference required to mark as booked')
            e.booking_reference=data.booking_reference.strip()
            e.confirmed_at=datetime.now(timezone.utc)
        e.status=data.status
    log(db,user,'enquiry.update',str(e.id));db.commit();return {'id':e.id,'status':e.status,'assigned_to_id':e.assigned_to_id}

class EnquiryNoteInput(BaseModel):
    message: str = Field(min_length=2,max_length=4000)
@app.get('/api/admin/enquiries/{id}/notes')
def read_enquiry_notes(id:int,_:User=Depends(require_admin),db:Session=Depends(get_db)):
    if not db.get(Enquiry,id):raise HTTPException(404,'Enquiry not found')
    rows=db.scalars(select(EnquiryNote).where(EnquiryNote.enquiry_id==id).order_by(EnquiryNote.created_at)).all()
    return [{'id':r.id,'message':r.message,'created_at':r.created_at.isoformat(),'by':db.get(User,r.actor_id).name} for r in rows]
@app.post('/api/admin/enquiries/{id}/notes',status_code=201)
def add_enquiry_note(id:int,data:EnquiryNoteInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    if not db.get(Enquiry,id):raise HTTPException(404,'Enquiry not found')
    r=EnquiryNote(enquiry_id=id,actor_id=user.id,message=data.message.strip());db.add(r);db.flush();log(db,user,'enquiry.note',str(id));db.commit();return {'id':r.id,'message':r.message}

@app.get('/api/admin/staff')
def staff(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [user_json(u) for u in db.scalars(select(User).where(User.role.in_(['admin','editor']),User.active.is_(True))).all()]

class StaffInput(BaseModel):
    name: str = Field(min_length=2,max_length=150)
    email: EmailStr
    username: str | None = Field(default=None,max_length=40)
    password: str = Field(min_length=12,max_length=128)
    role: Literal['admin','editor'] = 'editor'
@app.post('/api/admin/staff',status_code=201)
def add_staff(data:StaffInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    if db.scalar(select(User).where(User.email==data.email.lower())):raise HTTPException(409,'Email in use')
    username=clean_username(data.username)
    if username and db.scalar(select(User).where(User.username==username)):
        raise HTTPException(409,'Username already taken')
    member=User(name=data.name,email=data.email.lower(),username=username,
                password_hash=ph.hash(data.password),role=data.role,email_verified=True)
    db.add(member);db.flush();log(db,user,'staff.create',str(member.id));db.commit();return user_json(member)
class StaffUpdate(BaseModel):
    active: bool | None = None
    role: Literal['admin','editor'] | None = None
@app.patch('/api/admin/staff/{id}')
def edit_staff(id:int,data:StaffUpdate,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    member=db.get(User,id)
    if not member or member.role not in ('admin','editor'):raise HTTPException(404,'Staff member not found')
    if user.id==id and (data.active is False or data.role=='editor'):raise HTTPException(422,'You cannot remove your own admin access')
    if data.active is not None:member.active=data.active
    if data.role is not None:member.role=data.role
    member.auth_version+=1
    log(db,user,'staff.update',str(id));db.commit();return user_json(member)
@app.get('/api/admin/audit')
def admin_audit(user:User=Depends(require_manager),db:Session=Depends(get_db)):
    rows=db.scalars(select(Audit).order_by(Audit.id.desc()).limit(80)).all()
    return [{'event':a.event,'reference':a.reference,'at':a.created_at.isoformat(),'actor':(db.get(User,a.actor_id).name if db.get(User,a.actor_id) else 'Former staff')} for a in rows]

@app.get('/api/admin/cashback')
def admin_cashback(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [{'id':c.id,'enquiry_id':c.enquiry_id,'amount':float(c.amount) if c.amount is not None else None,'currency':c.currency,'status':c.status,'notes':c.notes} for c in db.scalars(select(Cashback)).all()]

@app.post('/api/admin/cashback',status_code=201)
def create_cashback(data:CashbackInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    if not db.get(Enquiry,data.enquiry_id):raise HTTPException(404,'Enquiry not found')
    if db.scalar(select(Cashback).where(Cashback.enquiry_id==data.enquiry_id)):raise HTTPException(409,'Cashback record exists')
    c=Cashback(**data.model_dump());db.add(c);db.flush();log(db,user,'cashback.create',str(c.id));db.commit();return {'id':c.id,'status':c.status}

@app.patch('/api/admin/cashback/{id}')
def update_cashback(id:int,data:CashbackInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    c=db.get(Cashback,id)
    if not c:raise HTTPException(404,'Record not found')
    if c.enquiry_id!=data.enquiry_id:raise HTTPException(422,'Cannot reassign a cashback to another enquiry')
    for k,v in data.model_dump().items():setattr(c,k,v)
    log(db,user,'cashback.update',str(c.id));db.commit();return {'id':c.id,'status':c.status}


def _seo_page_html(p,preview=False):
    if not preview:p=published_property(p)
    return render_property(p,prop_json(p,detail=True,staff=preview),PUBLIC_SITE_URL,preview=preview)

@app.get('/api/admin/properties/{id}/content-map')
def property_content_map(id:int, layout:str='', user:User=Depends(require_admin), db:Session=Depends(get_db)):
    """Prefill all thirteen visual sections from the actual rendered master."""
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Page not found')
    html=(render_latest(p,prop_json(p,detail=True,staff=True),[],PUBLIC_SITE_URL,preview=True) if layout=='listing2' else render_property(p,prop_json(p,detail=True,staff=True),PUBLIC_SITE_URL,preview=True))
    is_unpublished=not p.published
    return {
        'sections': describe(html),
        'source': 'approved-accom-master',
        'total_sections': len(SECTIONS),
        # Example data is only returned for unpublished pages; it is never
        # written to a property by this read-only endpoint.
        'template_sample': template_sample() if is_unpublished else None,
        'auto_prefill_template': should_autofill_template(p) if is_unpublished else False,
        'template_sample_unverified': True,
        'listing2_sample': listing2_sample() if is_unpublished else None,
        'auto_prefill_listing2': should_prefill_listing2(p) and (p.content_overrides or {}).get('listing.clean_start')!='1',
    }


@app.post('/api/admin/properties/{id}/preview-draft',response_class=HTMLResponse)
def preview_unsaved_property(id:int, data:dict, user:User=Depends(require_admin), db:Session=Depends(get_db)):
    """Render the actual approved template with the unsaved editor values.

    This endpoint is for staff only, never writes to the database and always
    disables indexing and public enquiries.
    """
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Page not found')
    if len(json.dumps(data,ensure_ascii=False))>150000:
        raise HTTPException(413,'Preview content is too large')
    html=render_draft(p,data,prop_json(p,detail=True,staff=True),PUBLIC_SITE_URL)
    return HTMLResponse(html,headers={
        'Cache-Control':'no-store',
        'X-Robots-Tag':'noindex, nofollow',
        'Content-Security-Policy':"script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'",
    })


@app.get('/property-v2/{slug}',response_class=HTMLResponse)
def latest_public_property(slug:str,db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.slug==slug,Property.published.is_(True),Property.archived.is_(False),Property.is_demo.is_(False)))
    if not p:raise HTTPException(404,'Listing not found')
    p=published_property(p)
    html=render_latest(p,prop_json(p,detail=True),[_archive_item(x) for x in _catalogue_rows(db)],PUBLIC_SITE_URL)
    return HTMLResponse(html,headers={'Cache-Control':'no-store','X-Robots-Tag':'noindex, follow','Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' https: data:; connect-src 'self'; frame-src https://maps.google.com; base-uri 'none'; object-src 'none'; frame-ancestors 'self'; form-action 'self'"})

@app.get('/api/admin/properties/{id}/latest-preview',response_class=HTMLResponse)
def latest_staff_preview(id:int,_:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Listing not found')
    html=render_latest(p,prop_json(p,detail=True,staff=True),[_archive_item(x) for x in _catalogue_rows(db)],PUBLIC_SITE_URL,preview=True)
    return HTMLResponse(html,headers={'Cache-Control':'no-store','X-Robots-Tag':'noindex, nofollow'})

@app.post('/api/admin/properties/{id}/latest-preview',response_class=HTMLResponse)
def latest_unsaved_preview(id:int,data:dict,standalone:bool=False,_:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Listing not found')
    if len(json.dumps(data,ensure_ascii=False))>150000:raise HTTPException(413,'Preview content is too large')
    transient,snapshot=draft_values(p,data,prop_json(p,detail=True,staff=True))
    html=render_latest(transient,snapshot,[_archive_item(x) for x in _catalogue_rows(db)],PUBLIC_SITE_URL,preview=True,standalone=standalone)
    return HTMLResponse(html,headers={'Cache-Control':'no-store','X-Robots-Tag':'noindex, nofollow'})

@app.get('/archive-assets/property-v2.js')
def latest_property_script():
    return Response((Path(__file__).with_name('cms_references')/'property-v2.js').read_text(encoding='utf-8'),media_type='application/javascript',headers={'Cache-Control':'no-cache','X-Content-Type-Options':'nosniff'})

@app.get('/property/{slug}',response_class=HTMLResponse)
def seo_property(slug:str,preview_token:str|None=None,db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.slug==slug))
    if not p:return _redirect_or_404(db,'/property/'+slug) if not preview_token else _not_found()
    preview=False
    if preview_token:
        try:
            claim=jwt.decode(preview_token,JWT_SECRET,algorithms=['HS256'])
            user=db.get(User,int(claim['sub']))
            preview=(claim.get('scope')=='accom-property-preview' and claim.get('property_id')==p.id
                and user is not None and user.active and user.role in ('admin','editor')
                and user.auth_version==claim.get('av'))
        except Exception:preview=False
    if not preview and (not p.published or p.archived or published_property(p).is_demo):return _redirect_or_404(db,'/property/'+slug) if not preview_token else _not_found()
    if not preview:p=published_property(p)
    directives=['noindex','nofollow'] if preview else ['noindex' if p.noindex else 'index','nofollow' if p.nofollow else 'follow']+[k for k in ('noarchive','noimageindex','nosnippet') if getattr(p,k,False)]
    # The new scalable Listing Page 2 drafts must publish the same layout that
    # staff edit and preview. Preserve the renderer for older live records.
    native=(p.content_overrides or {}).get('listing.clean_start')=='1'
    html=render_latest(p,prop_json(p,detail=True,staff=preview),[_archive_item(x) for x in _catalogue_rows(db)],PUBLIC_SITE_URL,preview=preview,canonical_live=not preview) if native else _seo_page_html(p,preview)
    return HTMLResponse(html,headers={
       'Cache-Control':'no-store' if preview else 'public, max-age=60',
       'Referrer-Policy':'no-referrer' if preview else 'strict-origin-when-cross-origin',
       'X-Robots-Tag':','.join(directives),
       'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' https: data:; connect-src 'self'; frame-src https://maps.google.com; base-uri 'none'; object-src 'none'; frame-ancestors 'self'; form-action 'self'" if native else "script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'"})

@app.post('/api/admin/properties/{id}/preview-link')
def property_preview_link(id:int,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Page not found')
    preview_token=jwt.encode({'sub':str(user.id),'scope':'accom-property-preview',
        'property_id':p.id,'av':user.auth_version,
        'exp':datetime.now(timezone.utc)+timedelta(minutes=5)},JWT_SECRET,algorithm='HS256')
    return {'url':'/property/'+quote(p.slug)+'?preview_token='+quote(preview_token),
        'expires_in_seconds':300}

@app.get('/sitemap.xml',response_class=HTMLResponse)
def sitemap(db:Session=Depends(get_db)):
    pages=[p for p in _catalogue_rows(db) if not p.noindex]
    nodes=''.join(f'<url><loc>{escape(PUBLIC_SITE_URL+"/property/"+quote(p.slug))}</loc></url>' for p in pages)
    editorials=db.scalars(select(EditorialPage).where(EditorialPage.published.is_(True),EditorialPage.archived.is_(False),func.coalesce(EditorialPage.published_noindex,EditorialPage.noindex).is_(False))).all()
    nodes+=''.join(f'<url><loc>{escape(PUBLIC_SITE_URL+"/site/"+quote(p.slug))}</loc></url>' for p in editorials)
    city_keys=sorted({city_slug(p.city) for p in pages if not p.is_demo and city_slug(p.city)})
    if city_keys:nodes+=f'<url><loc>{escape(PUBLIC_SITE_URL+"/listings")}</loc></url>'
    nodes+=''.join(f'<url><loc>{escape(PUBLIC_SITE_URL+"/listings/"+key)}</loc></url>' for key in city_keys)
    return HTMLResponse('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+nodes+'</urlset>',media_type='application/xml')

# SEO management operates only on public CMS namespaces.
_REDIRECT_PATH=re.compile(r'^/(?:property|site|listings)/[a-z0-9][a-z0-9-]{0,239}$')

def _not_found():
    raise HTTPException(404,'Page not found')

def _public_path_exists(db,path):
    if path=='/listings':return True
    if not _REDIRECT_PATH.fullmatch(path):return False
    kind,slug=path.strip('/').split('/')
    if kind=='property':
        p=db.scalar(select(Property).where(Property.slug==slug,Property.published.is_(True),Property.archived.is_(False)))
        return bool(p and not published_property(p).is_demo)
    if kind=='site':
        return db.scalar(select(EditorialPage.id).where(EditorialPage.slug==slug,EditorialPage.published.is_(True),EditorialPage.archived.is_(False))) is not None
    return any(city_slug(p.city)==slug for p in _catalogue_rows(db))

def _redirect_or_404(db,path):
    if _REDIRECT_PATH.fullmatch(path):
        rule=db.scalar(select(SeoRedirect).where(SeoRedirect.source==path,SeoRedirect.active.is_(True)))
        if rule and _public_path_exists(db,rule.destination):
            return RedirectResponse(rule.destination,status_code=rule.status_code,headers={'Cache-Control':'no-store'})
    return _not_found()

def _redirect_info(db,rule):
    return {'id':rule.id,'source':rule.source,'destination':rule.destination,'status_code':rule.status_code,
            'active':rule.active,'version':rule.version,'source_live':_public_path_exists(db,rule.source),
            'destination_live':_public_path_exists(db,rule.destination)}

class RedirectInput(BaseModel):
    source:str=Field(max_length=280)
    destination:str=Field(max_length=280)
    status_code:Literal[301,302]=301
    active:bool=True
    version:int|None=Field(default=None,ge=1)

def _validate_redirect(db,data,id=None):
    if not _REDIRECT_PATH.fullmatch(data.source) or not (data.destination=='/listings' or _REDIRECT_PATH.fullmatch(data.destination)):
        raise HTTPException(422,'Use an exact internal /property/, /site/ or /listings/ path')
    if data.source==data.destination:raise HTTPException(422,'Source and destination must differ')
    if _public_path_exists(db,data.source):raise HTTPException(409,'The source is a published page. Archive it before redirecting.')
    if not _public_path_exists(db,data.destination):raise HTTPException(422,'Destination must be an existing published page')
    conflict=db.scalar(select(SeoRedirect).where(SeoRedirect.source==data.source))
    if conflict and conflict.id!=id:raise HTTPException(409,'Redirect source already exists')

@app.get('/api/admin/seo/redirects')
def seo_redirects(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [_redirect_info(db,r) for r in db.scalars(select(SeoRedirect).order_by(SeoRedirect.id.desc())).all()]

@app.post('/api/admin/seo/redirects',status_code=201)
def add_seo_redirect(data:RedirectInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    _validate_redirect(db,data)
    rule=SeoRedirect(**data.model_dump(exclude={'version'}))
    db.add(rule)
    try:
        db.flush();log(db,user,'seo.redirect.create',str(rule.id));db.commit()
    except IntegrityError:
        db.rollback();raise HTTPException(409,'Redirect source already exists')
    return _redirect_info(db,rule)

@app.patch('/api/admin/seo/redirects/{id}')
def update_seo_redirect(id:int,data:RedirectInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    rule=db.scalar(select(SeoRedirect).where(SeoRedirect.id==id).with_for_update())
    if not rule:raise HTTPException(404,'Redirect not found')
    if data.version!=rule.version:raise HTTPException(409,'Redirect changed. Reload before editing.')
    # A stale rule can always be disabled, even if its destination was archived.
    if data.active or data.source!=rule.source or data.destination!=rule.destination:_validate_redirect(db,data,id)
    for k,v in data.model_dump(exclude={'version'}).items():setattr(rule,k,v)
    rule.version+=1
    try:
        log(db,user,'seo.redirect.update',str(id));db.commit()
    except IntegrityError:
        db.rollback();raise HTTPException(409,'Redirect source already exists')
    return _redirect_info(db,rule)

@app.delete('/api/admin/seo/redirects/{id}')
def delete_seo_redirect(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    rule=db.get(SeoRedirect,id)
    if not rule:raise HTTPException(404,'Redirect not found')
    db.delete(rule);log(db,user,'seo.redirect.delete',str(id));db.commit()
    return {'deleted':True}

def _seo_metadata(title,description,canonical,robots):
    issues=[]
    if not title.strip():issues.append('Missing SEO title')
    elif len(title)>60:issues.append('Long SEO title')
    if not description.strip():issues.append('Missing meta description')
    elif not 70<=len(description)<=160:issues.append('Review description length')
    return {'title':title,'description':description,'canonical':canonical,'robots':robots,'issues':issues}

@app.get('/api/admin/seo/status')
def seo_status(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    rows=[]
    for p in db.scalars(select(Property).order_by(Property.name)).all():
        if p.is_demo:continue
        path='/property/'+p.slug
        def meta(v):
            robots=','.join(['noindex' if v.noindex else 'index','nofollow' if v.nofollow else 'follow']+[k for k in ('noarchive','noimageindex','nosnippet') if getattr(v,k,False)])
            return _seo_metadata(v.seo_title or '',v.meta_description or '',v.canonical_override or PUBLIC_SITE_URL+path,robots)
        live=published_property(p) if p.published and not p.archived else None
        rows.append({'id':p.id,'kind':'property','name':p.name,'path':path,'state':'archived' if p.archived else 'published' if live else 'draft',
                     'pending_changes':bool(live and p.edit_version!=p.published_version),'draft':meta(p),'live':meta(live) if live else None,
                     'in_sitemap':bool(live and not live.noindex)})
    for p in db.scalars(select(EditorialPage).order_by(EditorialPage.title)).all():
        path='/site/'+p.slug
        draft=_seo_metadata(p.seo_title or '',p.meta_description or '',PUBLIC_SITE_URL+path,'noindex,nofollow' if p.noindex else 'index,follow')
        live=None
        if p.published and not p.archived:
            html=BeautifulSoup(p.published_html or '', 'html.parser')
            title=html.title.get_text() if html.title else p.seo_title
            desc=html.select_one('meta[name=description]')
            robots=html.select_one('meta[name=robots]')
            live=_seo_metadata(title,desc.get('content','') if desc else p.meta_description,PUBLIC_SITE_URL+path,robots.get('content','') if robots else ('noindex,nofollow' if p.published_noindex else 'index,follow'))
        rows.append({'id':p.id,'kind':'editorial','name':p.title,'path':path,'state':'archived' if p.archived else 'published' if live else 'draft',
                     'pending_changes':bool(live and p.edit_version!=p.published_version),'draft':draft,'live':live,
                     'in_sitemap':bool(live and not (p.published_noindex if p.published_noindex is not None else p.noindex))})
    cities=sorted({city_slug(p.city) for p in _catalogue_rows(db) if not p.noindex and city_slug(p.city)})
    return {'pages':rows,'sitemap_url':PUBLIC_SITE_URL+'/sitemap.xml','robots_url':PUBLIC_SITE_URL+'/robots.txt',
            'indexable_count':sum(row['in_sitemap'] for row in rows)+len(cities)+(1 if cities else 0),'city_count':len(cities)}

@app.get('/robots.txt',response_class=PlainTextResponse)
def robots():
    return f'User-agent: *\nDisallow: /admin\nDisallow: /student\nSitemap: {PUBLIC_SITE_URL}/sitemap.xml\n'


# Approved HTML templates are for editorial pages. Accommodation listings remain
# native structured components so rooms, price filters and enquiries keep working.
_ALLOWED_TAGS={'html','head','body','main','section','article','div','span','h1','h2','h3','h4','h5','h6',
 'p','strong','b','em','i','ul','ol','li','a','img','figure','figcaption','blockquote','br','hr','small','header','footer','nav'}
_ALLOWED_ATTRS={'class','id','alt','title','href','src','role','aria-label'}
def _safe_template(html):
    soup=BeautifulSoup(html,'html.parser')
    for tag in list(soup.find_all(True)):
        if tag.name not in _ALLOWED_TAGS:
            # Remove scripts, styles, forms, embeds and unknown elements entirely.
            tag.decompose()
            continue
        for attr in list(tag.attrs):
            if attr not in _ALLOWED_ATTRS:del tag[attr]
        for attr in ('href','src'):
            if tag.has_attr(attr):
                url=str(tag[attr]).strip()
                if not (url.startswith('/') and not url.startswith('//')) and not re.fullmatch(r'https://[^\s<>"\']+',url):
                    del tag[attr]
    return soup

def _extract_template(source):
    soup=_safe_template(source)
    blocks=soup.find_all('section')
    if not blocks:blocks=soup.find_all('main')
    if not blocks:blocks=[soup.body or soup]
    sections=[];fields=[]
    for i,section in enumerate(blocks):
        sid='section_'+str(i+1)
        section['data-ac-section']=sid
        heading=section.find(['h1','h2','h3','h4','h5','h6'])
        sections.append({'id':sid,'name':heading.get_text(' ',strip=True)[:70] if heading else 'Section '+str(i+1),'order':i+1})
        nodes=section.find_all(['h1','h2','h3','h4','h5','h6','p','a','img'])
        for j,node in enumerate(nodes):
            if len(fields)>=240:break
            kind='image' if node.name=='img' else 'link' if node.name=='a' else 'text'
            attr='src' if kind=='image' else 'href' if kind=='link' else 'text'
            value=str(node.get(attr,'')) if attr!='text' else node.get_text(' ',strip=True)
            if not value:continue
            key=f'{sid}_field_{j+1}'
            node['data-ac-field']=key
            fields.append({'key':key,'section_id':sid,'label':('Image' if kind=='image' else 'Link' if kind=='link' else node.name.upper())+' '+str(j+1),'kind':kind,'tag':node.name,'attr':attr,'default':value[:4000],'mode':'page'})
    return str(soup),sections,fields

def _template_revision(t):
    return hashlib.sha256(json.dumps([t.source_html,t.sections,t.fields,t.approved],sort_keys=True,ensure_ascii=False).encode()).hexdigest()

# Keep historical rows for dependent pages and rollback; no schema change.
TEMPLATE_RESET_AT=datetime(2026,11,29,13,19,24,tzinfo=timezone.utc) if APP_ENVIRONMENT=='production' else None
def _template_retired(t):
    if TEMPLATE_RESET_AT is None or t.updated_at is None:return False
    stamp=t.updated_at
    if stamp.tzinfo is None:stamp=stamp.replace(tzinfo=timezone.utc)
    return stamp<=TEMPLATE_RESET_AT

def _template_info(t):
    return {'id':t.id,'name':t.name,'approved':t.approved,'retired':_template_retired(t),'sections':t.sections,'fields':t.fields,'revision':_template_revision(t)}

def _editorial_info(p):
    return {'id':p.id,'kind':'editorial','page_module':p.page_module,'template_id':p.template_id,'title':p.title,'slug':p.slug,'values':p.values,'seo_title':p.seo_title,'meta_description':p.meta_description,'noindex':p.noindex,'published':p.published,'archived':p.archived,'edit_version':p.edit_version,'published_version':p.published_version,'has_unpublished_changes':bool(p.published and p.published_version!=p.edit_version)}

def _render_editorial(t,p,preview=False):
    soup=BeautifulSoup(t.source_html,'html.parser')
    for field in t.fields:
        if field.get('mode')!='page':continue
        node=soup.find(attrs={'data-ac-field':field['key']})
        if not node:continue
        value=str((p.values or {}).get(field['key'],field['default']))[:4000]
        if field['kind']=='text':node.clear();node.append(value)
        elif field['kind']=='image' and re.fullmatch(r'https://[^\s]+',value):node['src']=value
        elif field['kind']=='link' and (value.startswith('/') and not value.startswith('//') or re.fullmatch(r'https://[^\s]+',value)):node['href']=value
    # Editorial templates cannot execute JavaScript, even on their own published URLs.
    body=str(soup.body or soup)
    head=f'<meta name="robots" content="{"noindex,nofollow" if preview or p.noindex else "index,follow"}">' \
         +f'<title>{escape(p.seo_title or p.title)}</title><meta name="description" content="{escape(p.meta_description,quote=True)}">'
    canonical=PUBLIC_SITE_URL+'/site/'+quote(p.slug)
    return '<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+head+f'<link rel="canonical" href="{escape(canonical,quote=True)}">' \
           +'<style>body{font:15px/1.6 system-ui, sans-serif;max-width:1160px;margin:auto;padding:35px;color:#161616}img{max-width:100%;height:auto}section{margin-bottom:36px}h1,h2,h3{line-height:1.16}a{color:#d7191d}</style></head><body>'+body+'</body></html>'

@app.get('/api/admin/templates')
def get_templates(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [_template_info(t) for t in db.scalars(select(ContentTemplate).order_by(ContentTemplate.id.desc())).all()]

@app.post('/api/admin/projects/inspect')
async def inspect_uploaded_project(file:UploadFile=File(...),user:User=Depends(require_manager)):
    """Inspect a JSX/TSX/Vue/Astro source file or ZIP without running build code."""
    raw=await file.read(24*1024*1024+1)
    if len(raw)>24*1024*1024:raise HTTPException(413,'Project must be 24 MB or smaller')
    try:return inspect_project(file.filename or 'project.zip',raw)
    except ValueError as error:raise HTTPException(422,str(error)) from error

@app.post('/api/admin/templates/import-project',status_code=201)
async def import_static_project_template(
    file:UploadFile=File(...),source_path:str=Form(...),name:str=Form(''),
    user:User=Depends(require_manager),db:Session=Depends(get_db)
):
    """Only import meaningful static HTML from an archive; never execute source projects."""
    if not (file.filename or '').lower().endswith('.zip'):
        raise HTTPException(422,'Choose a ZIP project containing a built HTML page')
    raw=await file.read(24*1024*1024+1)
    if len(raw)>24*1024*1024:raise HTTPException(413,'Project must be 24 MB or smaller')
    try:source=extract_html_from_zip(raw,source_path)
    except ValueError as error:raise HTTPException(422,str(error)) from error
    clean,sections,fields=_extract_template(source)
    if not fields:raise HTTPException(422,'No editable content detected in the selected HTML page')
    label=name.strip() or source_path.rsplit('/',1)[-1].rsplit('.',1)[0]
    t=ContentTemplate(name=label[:160],source_html=clean,sections=sections,fields=fields)
    db.add(t);db.flush();log(db,user,'template.import.project',str(t.id));db.commit()
    return _template_info(t)

@app.post('/api/admin/templates',status_code=201)
async def upload_template(file:UploadFile=File(...),name:str=Form(''),user:User=Depends(require_manager),db:Session=Depends(get_db)):
    if not (file.filename or '').lower().endswith('.html'):raise HTTPException(422,'Upload an .html file')
    raw=await file.read(1500001)
    if len(raw)>1500000:raise HTTPException(413,'HTML must be under 1.5 MB')
    try:source=raw.decode('utf-8')
    except UnicodeDecodeError:raise HTTPException(422,'Use UTF-8 encoded HTML')
    clean,sections,fields=_extract_template(source)
    if not fields:raise HTTPException(422,'No editable text or image fields detected')
    t=ContentTemplate(name=(name.strip() or (file.filename or 'Template')[:-5])[:160],source_html=clean,sections=sections,fields=fields)
    db.add(t);db.flush();log(db,user,'template.upload',str(t.id));db.commit();return _template_info(t)

class TemplateMappingInput(BaseModel):
    fields: list[dict]
    approved: bool = False
@app.patch('/api/admin/templates/{id}')
def update_template(id:int,data:TemplateMappingInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    t=db.get(ContentTemplate,id)
    if not t:raise HTTPException(404,'Template not found')
    if _template_retired(t):raise HTTPException(409,'This template was retired during the Listing Page 2 reset')
    expected={f['key']:f for f in t.fields}
    if {f.get('key') for f in data.fields}!=set(expected):raise HTTPException(422,'The original field mapping must be preserved')
    updated=[]
    for f in data.fields:
        prev=expected[f['key']]
        mode=f.get('mode')
        if mode not in ('static','page'):raise HTTPException(422,'Field mode must be static or page')
        updated.append({**prev,'mode':mode,'label':str(f.get('label') or prev['label'])[:100]})
    if (updated!=t.fields or data.approved!=t.approved) and db.scalar(select(EditorialPage.id).where(EditorialPage.template_id==id).limit(1)):
        raise HTTPException(409,'Template is in use. Duplicate it before changing field permissions.')
    t.fields=updated;t.approved=data.approved;t.updated_at=datetime.now(timezone.utc)
    log(db,user,'template.mapping',str(t.id));db.commit();return _template_info(t)


class TemplateSectionInput(BaseModel):
    operation: Literal['reorder','delete','duplicate','import']
    revision: str
    section_id: str = ''
    source_template_id: int | None = None
    ordered_section_ids: list[str] = Field(default_factory=list,max_length=120)

def _section_nodes(soup,sections):
    ids=[s['id'] for s in sections]
    nodes=[soup.find(attrs={'data-ac-section':sid}) for sid in ids]
    if not nodes or any(n is None or n.name!='section' for n in nodes) or any(n.parent is not nodes[0].parent for n in nodes):
        raise HTTPException(422,'Structural editing requires sibling HTML section elements. Import a flat section layout first.')
    if len(set(ids))!=len(ids):
        raise HTTPException(422,'Duplicate section identifiers')
    return dict(zip(ids,nodes))

def _edit_template_structure(target,operation,section_id='',ordered_ids=None,source=None):
    soup=BeautifulSoup(target.source_html,'html.parser')
    sections=[dict(s) for s in target.sections]
    fields=[dict(f) for f in target.fields]
    nodes=_section_nodes(soup,sections)
    ids=list(nodes)
    if operation=='reorder':
        order=ordered_ids or []
        if len(order)!=len(ids) or set(order)!=set(ids):
            raise HTTPException(422,'Every section must appear exactly once')
        # Keep unrelated siblings in their original slots.
        placeholders=[]
        for sid in ids:
            marker=soup.new_tag('span')
            nodes[sid].replace_with(marker)
            placeholders.append(marker)
        for marker,sid in zip(placeholders,order):marker.replace_with(nodes[sid])
        by_id={s['id']:s for s in sections}
        sections=[by_id[sid] for sid in order]
    elif operation=='delete':
        if section_id not in nodes:raise HTTPException(404,'Section not found')
        if len(ids)<=1:raise HTTPException(422,'Keep at least one section')
        nodes[section_id].decompose()
        sections=[s for s in sections if s['id']!=section_id]
        fields=[f for f in fields if f['section_id']!=section_id]
    else:
        origin=source if operation=='import' else target
        if origin is None:raise HTTPException(422,'Choose a source template')
        source_soup=BeautifulSoup(origin.source_html,'html.parser')
        origin_nodes=_section_nodes(source_soup,origin.sections)
        if section_id not in origin_nodes:raise HTTPException(404,'Source section not found')
        if len(sections)>=120:raise HTTPException(422,'Maximum 120 sections')
        source_fields=[f for f in origin.fields if f['section_id']==section_id]
        if len(fields)+len(source_fields)>240:raise HTTPException(422,'Maximum 240 fields')
        new_id='section_'+uuid.uuid4().hex[:16]
        copied=origin_nodes[section_id].extract()
        copied['data-ac-section']=new_id
        keys={f['key']:new_id+'_field_'+str(i+1) for i,f in enumerate(source_fields)}
        for node in [copied,*copied.find_all(True)]:
            node.attrs.pop('id',None)
            if node.has_attr('data-ac-field'):
                old=node['data-ac-field']
                if old in keys:node['data-ac-field']=keys[old]
                else:node.attrs.pop('data-ac-field',None)
        for f in source_fields:fields.append({**f,'key':keys[f['key']],'section_id':new_id,'mode':'static'})
        original=next(s for s in origin.sections if s['id']==section_id)
        new_section={'id':new_id,'name':(original['name']+(' (copy)' if operation=='duplicate' else ''))[:70],'order':0}
        if operation=='duplicate':
            nodes[section_id].insert_after(copied)
            sections.insert(ids.index(section_id)+1,new_section)
        else:
            nodes[ids[-1]].insert_after(copied)
            sections.append(new_section)
    for i,s in enumerate(sections):s['order']=i+1
    order={s['id']:s['order'] for s in sections}
    fields.sort(key=lambda f:order[f['section_id']])
    return str(soup),sections,fields

@app.post('/api/admin/templates/{id}/fork',status_code=201)
def fork_template(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    t=db.get(ContentTemplate,id)
    if not t:raise HTTPException(404,'Template not found')
    if _template_retired(t):raise HTTPException(409,'This template was retired during the Listing Page 2 reset')
    copy=ContentTemplate(name=(t.name[:145]+' (copy)'),source_html=t.source_html,sections=t.sections,fields=t.fields,approved=False)
    db.add(copy);db.flush();log(db,user,'template.fork',str(copy.id));db.commit()
    return _template_info(copy)

@app.post('/api/admin/templates/{id}/sections')
def edit_template_sections(id:int,data:TemplateSectionInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    t=db.scalar(select(ContentTemplate).where(ContentTemplate.id==id).with_for_update())
    if not t:raise HTTPException(404,'Template not found')
    if _template_retired(t):raise HTTPException(409,'This template was retired during the Listing Page 2 reset')
    if data.revision!=_template_revision(t):raise HTTPException(409,'Template changed. Reload it before editing.')
    if db.scalar(select(EditorialPage.id).where(EditorialPage.template_id==id).limit(1)):
        raise HTTPException(409,'Template is in use. Duplicate the template before changing its structure.')
    source=db.get(ContentTemplate,data.source_template_id) if data.source_template_id is not None else None
    if source and _template_retired(source):raise HTTPException(409,'Source template was retired')
    t.source_html,t.sections,t.fields=_edit_template_structure(t,data.operation,data.section_id,data.ordered_section_ids,source)
    t.approved=False
    t.updated_at=datetime.now(timezone.utc)
    log(db,user,'template.section.'+data.operation,str(id));db.commit()
    return _template_info(t)

@app.get('/api/admin/templates/{id}/preview',response_class=HTMLResponse)
def preview_template(id:int,_:User=Depends(require_admin),db:Session=Depends(get_db)):
    t=db.get(ContentTemplate,id)
    if not t:raise HTTPException(404,'Template not found')
    fake=type('Sample',(),{'title':t.name,'seo_title':t.name,'meta_description':'Preview only','slug':'preview','values':{},'noindex':True})()
    return HTMLResponse(_render_editorial(t,fake,preview=True),headers={'Content-Security-Policy':"default-src 'none'; img-src https: data:; style-src 'unsafe-inline'; sandbox"})

class EditorialInput(BaseModel):
    template_id:int
    page_module:Literal['category','solution']='category'
    title:str=Field(min_length=3,max_length=220)
    slug:str=''
    values:dict[str,str]=Field(default_factory=dict)
    seo_title:str=''
    meta_description:str=''
    noindex:bool=False
    edit_version:int|None=None

@app.get('/api/admin/pages')
def get_editorial_pages(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [_editorial_info(p) for p in db.scalars(select(EditorialPage).order_by(EditorialPage.id.desc())).all()]

@app.post('/api/admin/pages',status_code=201)
def create_editorial_page(data:EditorialInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    t=db.get(ContentTemplate,data.template_id)
    if not t or not t.approved or _template_retired(t):raise HTTPException(422,'Choose an approved template')
    slug=slugify(data.slug or data.title)
    if not slug or db.scalar(select(EditorialPage).where(EditorialPage.slug==slug)):raise HTTPException(409,'Page slug in use')
    allowed={f['key'] for f in t.fields if f['mode']=='page'}
    if any(k not in allowed or not isinstance(v,str) for k,v in data.values.items()):raise HTTPException(422,'Values contain fields that are not editable')
    p=EditorialPage(template_id=t.id,page_module=data.page_module,title=data.title,slug=slug,values=data.values,seo_title=data.seo_title,meta_description=data.meta_description,noindex=data.noindex)
    db.add(p);db.flush();log(db,user,'editorial.create',str(p.id));db.commit();return _editorial_info(p)

@app.patch('/api/admin/pages/{id}')
def update_editorial_page(id:int,data:EditorialInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.scalar(select(EditorialPage).where(EditorialPage.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    if p.archived:raise HTTPException(409,'Restore the page before editing')
    if p.published and user.role!='admin':raise HTTPException(403,'Only admins can change published pages')
    if data.edit_version is None:raise HTTPException(428,'edit_version required')
    if data.edit_version!=p.edit_version:raise HTTPException(409,'Page changed by another editor')
    if data.template_id!=p.template_id:raise HTTPException(422,'Template cannot change after page creation')
    if 'page_module' in data.model_fields_set and data.page_module!=p.page_module:raise HTTPException(422,'Page module cannot change after creation')
    t=db.get(ContentTemplate,p.template_id)
    allowed={f['key'] for f in t.fields if f['mode']=='page'}
    if any(k not in allowed or not isinstance(v,str) for k,v in data.values.items()):raise HTTPException(422,'Only approved variable fields may be edited')
    slug=slugify(data.slug or data.title)
    if not slug:raise HTTPException(422,'Invalid slug')
    if p.published and slug!=p.slug:raise HTTPException(409,'Published page URLs cannot be changed while live')
    if db.scalar(select(EditorialPage).where(EditorialPage.slug==slug,EditorialPage.id!=id)):raise HTTPException(409,'Slug already used')
    for k in ('title','values','seo_title','meta_description','noindex'):setattr(p,k,getattr(data,k))
    p.slug=slug;p.edit_version+=1
    log(db,user,'editorial.update',str(id));db.commit();return _editorial_info(p)

@app.post('/api/admin/pages/{id}/publish')
def publish_editorial(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(EditorialPage).where(EditorialPage.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    if p.archived:raise HTTPException(409,'Restore the page before publishing')
    t=db.get(ContentTemplate,p.template_id)
    if not t or not t.approved or not p.seo_title.strip() or len(p.meta_description.strip())<40:
        raise HTTPException(422,'Approve template and complete SEO title and 40+ character meta description')
    p.published=True;p.edit_version+=1
    p.published_html=_render_editorial(t,p)
    p.published_version=p.edit_version
    p.published_noindex=p.noindex
    log(db,user,'editorial.publish',str(id));db.commit();return _editorial_info(p)


@app.post('/api/admin/pages/{id}/archive')
def archive_editorial(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(EditorialPage).where(EditorialPage.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    p.archived=True;p.published=False;p.edit_version+=1
    log(db,user,'editorial.archive',str(id));db.commit();return _editorial_info(p)

@app.post('/api/admin/pages/{id}/restore')
def restore_editorial(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(EditorialPage).where(EditorialPage.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    if not p.archived:raise HTTPException(409,'Page is not archived')
    p.archived=False;p.published=False;p.edit_version+=1
    log(db,user,'editorial.restore',str(id));db.commit();return _editorial_info(p)

@app.delete('/api/admin/pages/{id}')
def delete_editorial(id:int,edit_version:int=Query(...,ge=1),user:User=Depends(require_manager),db:Session=Depends(get_db)):
    page=db.scalar(select(EditorialPage).where(EditorialPage.id==id).with_for_update())
    if not page:raise HTTPException(404,'Page not found')
    if page.edit_version!=edit_version:raise HTTPException(409,'Page changed. Refresh before deleting.')
    if page.published:raise HTTPException(409,'Archive the published page before permanently deleting it.')
    log(db,user,'editorial.delete',str(id))
    db.delete(page)
    try:db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,'This page has linked records. Keep it archived instead.')
    return {'deleted':True,'id':id}

@app.get('/api/admin/pages/{id}/preview',response_class=HTMLResponse)
def preview_editorial(id:int,_:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(EditorialPage,id)
    if not p:raise HTTPException(404,'Page not found')
    t=db.get(ContentTemplate,p.template_id)
    return HTMLResponse(_render_editorial(t,p,preview=True),headers={'Content-Security-Policy':"default-src 'none'; img-src https: data:; style-src 'unsafe-inline'; sandbox"})

@app.get('/site/{slug}',response_class=HTMLResponse)
def public_editorial(slug:str,db:Session=Depends(get_db)):
    p=db.scalar(select(EditorialPage).where(EditorialPage.slug==slug,EditorialPage.published.is_(True),EditorialPage.archived.is_(False)))
    if not p:return _redirect_or_404(db,'/site/'+slug)
    t=db.get(ContentTemplate,p.template_id)
    return HTMLResponse(p.published_html or _render_editorial(t,p),headers={'Content-Security-Policy':"default-src 'none'; img-src https: data:; style-src 'unsafe-inline'; sandbox",'Cache-Control':'no-cache','X-Robots-Tag':'noindex, nofollow' if (p.published_noindex if p.published_noindex is not None else p.noindex) else 'index, follow'})


def _s3():
    if not S3_ENDPOINT_URL or not S3_ACCESS_KEY or not S3_SECRET_KEY:
        raise HTTPException(503,'Media storage is not configured')
    return boto3.client('s3',endpoint_url=S3_ENDPOINT_URL,aws_access_key_id=S3_ACCESS_KEY,
                        aws_secret_access_key=S3_SECRET_KEY,region_name='us-east-1')

@app.post('/api/admin/media',status_code=201)
async def upload_media(file:UploadFile=File(...),alt:str=Form(''),user:User=Depends(require_admin),db:Session=Depends(get_db)):
    raw=await file.read(8*1024*1024+1)
    if not raw or len(raw)>8*1024*1024:raise HTTPException(413,'Images must be below 8MB')
    try:
        Image.MAX_IMAGE_PIXELS=20_000_000
        with Image.open(io.BytesIO(raw)) as img:
            img.verify()
        with Image.open(io.BytesIO(raw)) as img:
            if img.format not in ('JPEG','PNG','WEBP'):
                raise HTTPException(422,'Use JPEG, PNG or WebP images')
            if img.width>5000 or img.height>5000:
                raise HTTPException(422,'Image dimensions must be at most 5000px')
            if img.width>2000 or img.height>2000:img.thumbnail((2000,2000))
            if img.mode not in ('RGB','L'):img=img.convert('RGB')
            output=io.BytesIO();img.save(output,format='JPEG',quality=83,optimize=True)
            payload=output.getvalue()
    except HTTPException:raise
    except (OSError,ValueError,UnidentifiedImageError,Image.DecompressionBombError):
        raise HTTPException(422,'Could not validate the image file')
    key='photos/'+uuid.uuid4().hex+'.jpg'
    try:
        storage=_s3()
        try:storage.head_bucket(Bucket=S3_BUCKET)
        except Exception:storage.create_bucket(Bucket=S3_BUCKET)
        storage.put_object(Bucket=S3_BUCKET,Key=key,Body=payload,ContentType='image/jpeg')
    except HTTPException:raise
    except Exception:raise HTTPException(503,'Photo storage is temporarily unavailable')
    asset=MediaAsset(object_key=key,filename=(file.filename or 'photo')[:220],mime_type='image/jpeg',alt=alt[:240],bytes=len(payload),uploaded_by=user.id)
    db.add(asset);db.flush();log(db,user,'media.upload',str(asset.id));db.commit()
    return {'id':asset.id,'url':'/api/media/'+str(asset.id),'alt':asset.alt,'bytes':asset.bytes}

@app.get('/api/admin/media')
def list_media(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [{'id':a.id,'url':'/api/media/'+str(a.id),'alt':a.alt,'filename':a.filename,'bytes':a.bytes} for a in db.scalars(select(MediaAsset).order_by(MediaAsset.id.desc()).limit(200)).all()]

class MediaMetadataInput(BaseModel):
    filename:str=Field(min_length=1,max_length=220)
    alt:str=Field(default='',max_length=240)

@app.patch('/api/admin/media/{id}')
def update_media_metadata(id:int,data:MediaMetadataInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    asset=db.get(MediaAsset,id)
    if not asset:raise HTTPException(404,'Asset not found')
    if not data.filename.strip():raise HTTPException(422,'Filename required')
    asset.filename=data.filename.strip();asset.alt=data.alt.strip()
    log(db,user,'media.metadata.update',str(id));db.commit()
    return {'id':asset.id,'url':'/api/media/'+str(asset.id),'alt':asset.alt,'filename':asset.filename,'bytes':asset.bytes}

def _asset_reference(value,id):
    if isinstance(value,dict):return any(_asset_reference(v,id) for v in value.values())
    if isinstance(value,list):return any(_asset_reference(v,id) for v in value)
    if not isinstance(value,str):return False
    path='/api/media/'+str(id)
    if value==path:return True
    if value.startswith(PUBLIC_SITE_URL+path) and value[len(PUBLIC_SITE_URL+path):] in ('',):return True
    return False

def _html_asset_reference(html,id):
    if not html:return False
    soup=BeautifulSoup(html,'html.parser')
    return any(_asset_reference(str(el.get('src','')),id) or _asset_reference(str(el.get('href','')),id)
               for el in soup.select('[src],[href]'))

@app.get('/api/admin/media/{id}/usage')
def media_usage(id:int,_:User=Depends(require_admin),db:Session=Depends(get_db)):
    if not db.get(MediaAsset,id):raise HTTPException(404,'Asset not found')
    usage=[]
    for p in db.scalars(select(Property)).all():
        draft=capture_property_snapshot(p)
        draft['rooms']=[room_json(r) for r in p.rooms]
        if _asset_reference(draft,id) or _asset_reference(p.custom_layers,id):
            usage.append({'kind':'property','id':p.id,'name':p.name,'version':'draft'})
        if p.published and not p.archived and _asset_reference(p.published_snapshot or {},id):
            usage.append({'kind':'property','id':p.id,'name':p.name,'version':'published'})
    for p in db.scalars(select(EditorialPage)).all():
        if _asset_reference(p.values,id):usage.append({'kind':'editorial','id':p.id,'name':p.title,'version':'draft'})
        if p.published and not p.archived and _html_asset_reference(p.published_html,id):
            usage.append({'kind':'editorial','id':p.id,'name':p.title,'version':'published'})
    for t in db.scalars(select(ContentTemplate)).all():
        if _asset_reference(t.fields,id) or _html_asset_reference(t.source_html,id):
            usage.append({'kind':'template','id':t.id,'name':t.name,'version':'template'})
    return usage

@app.get('/api/media/{id}')
def media_asset(id:int,db:Session=Depends(get_db)):
    a=db.get(MediaAsset,id)
    if not a:raise HTTPException(404,'Image not found')
    try:
        obj=_s3().get_object(Bucket=S3_BUCKET,Key=a.object_key)
        content=obj['Body'].read(8*1024*1024)
    except HTTPException:raise
    except Exception:raise HTTPException(503,'Image storage unavailable')
    return Response(content,media_type=a.mime_type,headers={'Cache-Control':'public, max-age=86400','X-Content-Type-Options':'nosniff'})
)
class OfferInput(BaseModel):
    title: str = Field(min_length=2,max_length=200)
    description: str = Field(min_length=2,max_length=2500)
    valid_until: date | None = None  # legacy compatibility; no longer displayed
    icon: str = Field(default='tag',max_length=40)
    more: bool | None = None
class ReviewInput(BaseModel):
    name: str = Field(min_length=2,max_length=180)
    quote: str = Field(min_length=2,max_length=2000)
    source_url: str = Field(pattern=r'^https://[^\s]+$')

class LinkedRoomPriceInput(BaseModel):
    id:int=Field(ge=1)
    edit_version:int=Field(ge=1)
    price:Decimal | None=Field(default=None,ge=0,le=10000000,max_digits=10,decimal_places=2)

class PropertyInput(BaseModel):
    room_price_updates:list[LinkedRoomPriceInput]=Field(default_factory=list,max_length=100)
    name: str = Field(min_length=3,max_length=220)
    slug: str = ''
    city: str = Field(default='',max_length=120)
    country: str = 'United Kingdom'
    address: str = ''
    postcode: str = ''
    university: str = ''
    description: str = ''
    content_overrides: dict[str,str] = Field(default_factory=dict)
    visual_styles: dict = Field(default_factory=dict)
    custom_layers: list[dict] = Field(default_factory=list)

    @field_validator('custom_layers')
    @classmethod
    def validate_custom_layers(cls,value):
        try:return valid_blocks(value)
        except TypeError:raise ValueError('Invalid custom layer value')

    @field_validator('visual_styles')
    @classmethod
    def validate_visual_styles(cls,value):
        return valid_styles(value)
    highlights: list[str] = Field(default_factory=list)
    highlight_descriptions: list[str] = Field(default_factory=list)
    amenities: list[str] = Field(default_factory=list)
    policies: list[PairInput] = Field(default_factory=list)
    payment_policies: list[PairInput] = Field(default_factory=list,max_length=30)
    ambassadors: list[AmbassadorInput] = Field(default_factory=list,max_length=12)
    section_order:list[str]=Field(default_factory=list,max_length=11)

    @field_validator('section_order')
    @classmethod
    def check_layout(cls,value):return validate_layout(value)
    faq: list[PairInput] = Field(default_factory=list)
    landmarks: list[LandmarkInput] = Field(default_factory=list)
    gallery: list[MediaInput] = Field(default_factory=list)

    @field_validator('gallery')
    @classmethod
    def one_gallery_highlight(cls, value):
        selected=False
        for photo in value:
            if photo.layout=='large':
                if selected:photo.layout='regular'
                selected=True
        return value
    floorplans: list[MediaInput] = Field(default_factory=list)
    tour_url: str = ''
    offers: list[OfferInput] = Field(default_factory=list)
    reviews: list[ReviewInput] = Field(default_factory=list)
    review_source_url: str = ''
    review_score: Decimal | None = Field(default=None,ge=0,le=5)
    review_count: int | None = Field(default=None,ge=0)
    seo_title: str = ''
    meta_description: str = ''
    noindex: bool = False
    nofollow: bool = False
    noarchive: bool = False
    noimageindex: bool = False
    nosnippet: bool = False
    static_sections: list[str] = Field(default_factory=list)
    canonical_override: str = Field(default='',max_length=2048)
    published: bool = False
    is_demo: bool = False
    edit_version: int | None = Field(default=None,ge=1)

    @field_validator('static_sections')
    @classmethod
    def validate_static_sections(cls, value):
        allowed={section_id for section_id,_ in SECTIONS}
        if len(value)>len(allowed) or len(value)!=len(set(value)) or any(item not in allowed for item in value):
            raise ValueError('Invalid or duplicate static page sections')
        return value

    @field_validator('canonical_override')
    @classmethod
    def validate_canonical_override(cls, value):
        if not value:
            return value
        try:
            parsed = urlsplit(value)
        except ValueError as exc:
            raise ValueError('Canonical override must be an absolute HTTPS URL') from exc
        if (parsed.scheme != 'https' or not parsed.hostname or
            parsed.username or parsed.password or parsed.fragment or
            any(char.isspace() or char in ('<', '>', '"', chr(39)) for char in value)):
            raise ValueError('Canonical override must be an absolute HTTPS URL without a fragment')
        return value

    @field_validator('content_overrides')
    @classmethod
    def validate_page_copy(cls, value):
        return valid_overrides(value)

class TenancyInput(BaseModel):
    weeks: int = Field(ge=0,le=104)
    start: str = Field(default='',max_length=80)
    end: str = Field(default='',max_length=80)
    weekly: Decimal | None = Field(default=None,ge=0)
    availability: str = Field(default='Confirm availability',max_length=100)
    illustrative: bool = False

class RoomInput(BaseModel):
    name: str = Field(min_length=2,max_length=180)
    room_type: str = 'En suite'
    details: str = ''
    size_sqm: Decimal | None = Field(default=None,ge=0)
    kitchen: str = ''
    bathroom: str = ''
    price: Decimal | None = Field(default=None,ge=0)
    currency: str = Field(default='GBP',pattern=r'^[A-Z]{3}$')
    price_period: Literal['week','month'] = 'week'
    available_from: date | None = None
    availability: Literal['available','enquire','unavailable'] = 'enquire'
    rate_checked_at: date | None = None
    source_url: str = ''
    image_url: str = ''
    image_alt: str = Field(default='',max_length=240)
    image_layout: Literal['regular','large'] = 'regular'
    tenancies: list[TenancyInput] = Field(default_factory=list,max_length=12)
    edit_version: int | None = Field(default=None,ge=1)
    parent_edit_version: int | None = Field(default=None,ge=1)
    active: bool = True
class EnquiryInput(BaseModel):
    property_id: int
    room_id: int | None = None
    name: str = Field(min_length=2,max_length=160)
    email: EmailStr
    phone: str = Field(default='',max_length=50)
    university: str = ''
    move_in_date: date | None = None
    message: str = Field(default='',max_length=3000)
    consent: bool
class EnquiryUpdate(BaseModel):
    booking_reference: str = Field(default='',max_length=120)
    status: Literal['new','contacted','in_progress','applied','booked','closed'] | None = None
    assigned_to_id: int | None = None
class CashbackInput(BaseModel):
    enquiry_id: int
    amount: Decimal | None = Field(default=None,ge=0)
    currency: str = 'GBP'
    status: Literal['under_review','eligible','approved','paid','ineligible'] = 'under_review'
    notes: str = ''

def _require_publish_ready(p, db):
    errors=[]
    if not p.city or len(p.city.strip())<2:errors.append('City')
    if not p.address or len(p.address.strip())<5:errors.append('Property address')
    if not p.description or len(p.description.strip())<25:errors.append('Description (at least 25 characters)')
    if not p.gallery:errors.append('At least one approved property photo')
    if p.is_demo:errors.append('Convert demonstration listing to verified property before publishing')
    if any(str(photo.get('url','')).startswith('/api/template-assets/listing2/') for photo in (p.gallery or [])+(p.floorplans or [])):errors.append('Replace original template photos with approved property photos')
    if any(str(r.image_url or '').startswith('/api/template-assets/listing2/') for r in p.rooms):errors.append('Replace original template room photos with approved property photos')
    if any(t.get('illustrative') for r in p.rooms for t in (r.tenancies or [])):
        errors.append('Illustrative tenancy prices cannot be published')
    rooms=db.scalars(select(Room).where(Room.property_id==p.id,Room.active.is_(True))).all()
    if not rooms:errors.append('At least one active room')
    if errors:raise HTTPException(422,'Complete before publishing: '+', '.join(errors))

def _fingerprint(request):
    # Avoid trusting client-supplied X-Forwarded-For headers.
    address=request.client.host if request.client else 'unknown'
    return hashlib.sha256((JWT_SECRET+address).encode()).hexdigest()

def _throttle(db, request, action, limit, minutes):
    key=_fingerprint(request)
    since=datetime.now(timezone.utc)-timedelta(minutes=minutes)
    count=db.scalar(select(func.count(RateEvent.id)).where(RateEvent.fingerprint==key,RateEvent.action==action,RateEvent.at>=since)) or 0
    if count>=limit:raise HTTPException(429,'Too many requests. Try again later.')
    db.add(RateEvent(fingerprint=key,action=action));db.commit()

def _claim_guest_enquiries(db, user):
    if user.role=='student' and user.email_verified:
        for e in db.scalars(select(Enquiry).where(Enquiry.student_id.is_(None),Enquiry.email==user.email.lower())).all():
            e.student_id=user.id
        db.commit()

def _send_verification(to, raw_token):
    if not SMTP_HOST or not SMTP_FROM:raise HTTPException(503,'Student registration is temporarily unavailable; email service is not configured')
    msg=EmailMessage()
    msg['Subject']='Verify your Accom by Emlen student account'
    msg['From']=SMTP_FROM
    msg['To']=to
    msg.set_content(f'Verify your Accom student account with this link: {PUBLIC_SITE_URL}/verify-email?token={quote(raw_token)}\n\nThis link expires in 30 minutes.')
    port=int(os.getenv('SMTP_PORT','587'))
    with smtplib.SMTP(SMTP_HOST,port,timeout=12) as client:
        client.starttls()
        if os.getenv('SMTP_USER'):
            client.login(os.getenv('SMTP_USER'),os.getenv('SMTP_PASSWORD',''))
        client.send_message(msg)

@app.get('/api/health')
def health():
    """Liveness only; use /api/health/ready to check dependent services."""
    return {'status':'ok'}


@lru_cache(maxsize=1)
def _migration_heads() -> set[str]:
    config = AlembicConfig(str(Path(__file__).resolve().parent / 'alembic.ini'))
    return set(ScriptDirectory.from_config(config).get_heads())


@app.get('/api/health/ready')
def readiness():
    """Check DB access, Alembic head and private media storage before routing traffic."""
    try:
        with SessionLocal() as db:
            db.execute(text('SELECT 1'))
            revisions = set(
                db.execute(text('SELECT version_num FROM alembic_version')).scalars()
            )
            if not revisions or revisions != _migration_heads():
                raise ValueError('Database schema differs from deployed revision')
            reset=db.scalar(select(Audit.reference).where(Audit.event==_RESET_EVENT).limit(1)) if APP_ENVIRONMENT=='production' else None
        # The media bucket can be created on the first upload; test object-store
        # connectivity without changing or creating user data in a health check.
        _s3().list_buckets()
    except Exception:
        # Never put database URLs, bucket names, provider errors or secrets in replies.
        raise HTTPException(status_code=503, detail='Service unavailable') from None
    return {'status':'ready',**({'listing_reset':reset} if reset else {})}

@app.post('/api/auth/register',status_code=201)
def register(data:Registration,request:Request,db:Session=Depends(get_db)):
    _throttle(db,request,'register',5,60)
    if len(data.password)<12:raise HTTPException(422,'Password must have at least 12 characters')
    if db.scalar(select(User).where(User.email==data.email.lower())):raise HTTPException(409,'Email already registered')
    username=clean_username(data.username)
    if username and db.scalar(select(User).where(User.username==username)):
        raise HTTPException(409,'Username already taken')
    dev_skip=(APP_ENVIRONMENT!='production' and os.getenv('DEV_AUTO_VERIFY_EMAIL')=='1')
    if not dev_skip and (not SMTP_HOST or not SMTP_FROM):raise HTTPException(503,'Email verification must be configured before student sign-up')
    u=User(name=data.name,email=data.email.lower(),username=username,password_hash=ph.hash(data.password),role='student',email_verified=dev_skip)
    db.add(u);db.flush()
    if dev_skip:
        _claim_guest_enquiries(db,u);db.commit();db.refresh(u)
        return {'token':token(u),'user':user_json(u),'verification_required':False}
    raw=secrets.token_urlsafe(36)
    db.add(EmailVerification(user_id=u.id,token_hash=hashlib.sha256(raw.encode()).hexdigest(),expires_at=datetime.now(timezone.utc)+timedelta(minutes=30)))
    db.commit()
    try:_send_verification(u.email,raw)
    except Exception:
        # Keep unverified, make email service failure visible without exposing token.
        raise HTTPException(503,'Could not send verification email; contact support')
    return {'verification_required':True,'message':'Check your email to verify your account.'}

class VerifyEmailInput(BaseModel):
    token: str = Field(min_length=30,max_length=200)

@app.post('/api/auth/verify-email')
def verify_email(data:VerifyEmailInput,db:Session=Depends(get_db)):
    row=db.scalar(select(EmailVerification).where(EmailVerification.token_hash==hashlib.sha256(data.token.encode()).hexdigest()))
    if not row:raise HTTPException(400,'Link invalid or already used')
    expires=row.expires_at.replace(tzinfo=timezone.utc) if row.expires_at.tzinfo is None else row.expires_at
    if expires<datetime.now(timezone.utc):raise HTTPException(400,'Verification link expired')
    u=db.get(User,row.user_id)
    if not u:raise HTTPException(404,'Account not found')
    u.email_verified=True;db.delete(row);_claim_guest_enquiries(db,u);db.commit();return {'verified':True}

@app.post('/api/auth/login')
def login(data:Credentials,request:Request,db:Session=Depends(get_db)):
    _throttle(db,request,'login',10,15)
    login_id=(data.identifier or data.email or '').strip().lower()
    if not login_id:raise HTTPException(422,'Enter your email or username')
    if '@' in login_id:
        u=db.scalar(select(User).where(User.email==login_id))
    else:
        u=db.scalar(select(User).where(User.username==login_id))
    if not u or not u.active or (u.email==DEMO_ADMIN_EMAIL and not local_demo_enabled()):
        raise HTTPException(401,'Incorrect credentials')
    try:ph.verify(u.password_hash,data.password)
    except Exception:raise HTTPException(401,'Incorrect credentials')
    if u.role=='student' and not u.email_verified:raise HTTPException(403,'Verify your email before signing in')
    _claim_guest_enquiries(db,u)
    return {'token':token(u),'user':user_json(u)}

class PasswordChange(BaseModel):
    current_password:str
    new_password:str=Field(min_length=12,max_length=128)
@app.post('/api/auth/change-password')
def change_password(data:PasswordChange,user:User=Depends(require_user),db:Session=Depends(get_db)):
    try:ph.verify(user.password_hash,data.current_password)
    except Exception:raise HTTPException(403,'Current password incorrect')
    user.password_hash=ph.hash(data.new_password);user.auth_version+=1
    db.commit();return {'changed':True,'sessions_revoked':True}

@app.get('/api/me')
def me(user:User=Depends(require_user)):return user_json(user)

@app.get('/api/properties')
def properties(q:str='',city:str='',university:str='',room_type:str='',max_price:float|None=Query(default=None,ge=0),db:Session=Depends(get_db)):
    result=[]
    for p in _catalogue_rows(db):
        if q and not any(q.casefold() in (getattr(p,key) or '').casefold() for key in ('name','city','university')):continue
        if city and city.casefold() not in p.city.casefold():continue
        if university and university.casefold() not in (p.university or '').casefold():continue
        rooms=[r for r in p.rooms if r.active and r.availability=='available']
        if room_type or max_price is not None:
            matching=[r for r in rooms if (not room_type or r.room_type.lower()==room_type.lower())
                      and (max_price is None or (r.price is not None and r.price<=Decimal(str(max_price))
                      and (not r.rate_checked_at or r.rate_checked_at>=date.today()-timedelta(days=30))))]
            if not matching:continue
        result.append(prop_json(p))
    return result

def _catalogue_rows(db):
    rows=db.scalars(select(Property).where(Property.published.is_(True),Property.archived.is_(False))).all()
    return sorted((v for p in rows if not (v:=published_property(p)).is_demo),key=lambda p:p.name.casefold())

def _archive_item(p):
    data=prop_json(p)
    data['room_types']=sorted({r.room_type for r in _public_rooms(p) if r.room_type})
    data['highlights']=list(p.highlights or [])
    data['bills_included']=any(str(v).strip().lower() in ('bills included','all bills included','utility bills included') for v in [*(p.highlights or []),*(p.amenities or [])])
    return data

@app.get('/listings',response_class=HTMLResponse)
@app.get('/listings/{slug}',response_class=HTMLResponse)
def public_archive(slug:str|None=None,db:Session=Depends(get_db)):
    records=_catalogue_rows(db)
    city_map={}
    for p in records:
        key=city_slug(p.city)
        if key:city_map.setdefault(key,p.city)
    city=city_map.get(slug) if slug else None
    if slug and not city:return _redirect_or_404(db,'/listings/'+slug)
    selected=[p for p in records if not slug or city_slug(p.city)==slug]
    indexable=any(not p.noindex for p in selected)
    html=render_archive([_archive_item(p) for p in selected],sorted(city_map.items(),key=lambda item:item[1].lower()),PUBLIC_SITE_URL,city,indexable)
    return HTMLResponse(html,headers={'Cache-Control':'no-cache','X-Robots-Tag':'index, follow' if indexable else 'noindex, follow',
        'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' https: data:; base-uri 'none'; object-src 'none'; form-action 'self'; frame-ancestors 'self'"})

@app.get('/api/admin/cms/cities')
def catalogue_cities(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    rows=db.scalars(select(Property).where(Property.archived.is_(False),Property.is_demo.is_(False)).order_by(Property.city)).all()
    groups={}
    def count(city,kind):
        key=city_slug(city)
        if key:groups.setdefault(key,{'slug':key,'city':city,'published':0,'drafts':0})[kind]+=1
    for p in rows:
        if p.published:count(published_property(p).city,'published')
        if not p.published or p.published_version!=p.edit_version:count(p.city,'drafts')
    return sorted(groups.values(),key=lambda g:g['city'].casefold())

@app.get('/archive-assets/archive.js')
def archive_script():
    return Response((Path(__file__).with_name('cms_references')/'archive.js').read_text(encoding='utf-8'),media_type='application/javascript',headers={'Cache-Control':'no-cache','X-Content-Type-Options':'nosniff'})

@app.get('/api/properties/{slug}')
def public_property(slug:str,db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.slug==slug,Property.published.is_(True),Property.archived.is_(False)))
    if not p or published_property(p).is_demo:raise HTTPException(404,'Listing not found')
    return prop_json(p,True)

@app.post('/api/enquiries',status_code=201)
def create_enquiry(data:EnquiryInput,request:Request,creds:HTTPAuthorizationCredentials | None=Depends(auth_scheme),db:Session=Depends(get_db)):
    _throttle(db,request,'enquiry',8,60)
    if not data.consent:raise HTTPException(422,'Contact consent is required')
    p=db.get(Property,data.property_id)
    if not p or not p.published or p.archived or published_property(p).is_demo:raise HTTPException(404,'Listing not found')
    if data.room_id and not any(r.id==data.room_id for r in published_property(p).rooms):raise HTTPException(422,'Room is not available on the published listing')
    student=None
    if creds and len(JWT_SECRET)>=32:
        try:
            claims=jwt.decode(creds.credentials,JWT_SECRET,algorithms=['HS256'])
            candidate=db.get(User,int(claims['sub']))
            if candidate and candidate.active and candidate.role=='student':
                if candidate.email!=data.email.lower():raise HTTPException(422,'Use your signed-in email address for portal tracking')
                student=candidate
        except HTTPException:raise
        except Exception:raise HTTPException(401,'Invalid or expired session')
    recent=datetime.now(timezone.utc)-timedelta(minutes=2)
    existing=db.scalar(select(Enquiry).where(Enquiry.email==data.email.lower(),Enquiry.property_id==p.id,Enquiry.room_id==data.room_id,Enquiry.message==data.message,Enquiry.created_at>=recent).order_by(Enquiry.id.desc()).limit(1))
    if existing:return {'id':existing.id,'status':existing.status,'message':'Enquiry already received; this is not a booking confirmation.'}
    e=Enquiry(property_id=p.id,room_id=data.room_id,student_id=student.id if student else None,name=data.name,email=data.email.lower(),phone=data.phone,university=data.university,move_in_date=data.move_in_date,message=data.message,consent_at=datetime.now(timezone.utc))
    db.add(e);db.commit();db.refresh(e)
    return {'id':e.id,'status':e.status,'message':'Enquiry received; this is not a booking confirmation.'}

@app.get('/api/me/overview')
def student_overview(user:User=Depends(require_user),db:Session=Depends(get_db)):
    if user.role!='student':raise HTTPException(403,'Student account required')
    saves=db.scalars(select(SavedProperty).where(SavedProperty.student_id==user.id)).all()
    enquiry_rows=db.scalars(select(Enquiry).where(Enquiry.student_id==user.id).order_by(Enquiry.created_at.desc())).all()
    cashback=[]
    if enquiry_rows:
        ids=[e.id for e in enquiry_rows]
        cashback=[{'enquiry_id':c.enquiry_id,'amount':float(c.amount) if c.amount is not None else None,'currency':c.currency,'status':c.status} for c in db.scalars(select(Cashback).where(Cashback.enquiry_id.in_(ids))).all()]
    return {'user':user_json(user),'saved':[prop_json(p) for s in saves if (p:=db.get(Property,s.property_id)) and p.published and not p.archived and not published_property(p).is_demo],'enquiries':[{'id':e.id,'property':db.get(Property,e.property_id).name,'status':e.status,'assigned_consultant':db.get(User,e.assigned_to_id).name if e.assigned_to_id and db.get(User,e.assigned_to_id) else None,'created_at':e.created_at.isoformat()} for e in enquiry_rows],'cashback':cashback}

@app.post('/api/me/saved/{property_id}',status_code=201)
def save_property(property_id:int,user:User=Depends(require_user),db:Session=Depends(get_db)):
    if user.role!='student':raise HTTPException(403,'Student account required')
    p=db.get(Property,property_id)
    if not p or not p.published or p.archived or published_property(p).is_demo:raise HTTPException(404,'Listing not found')
    if not db.scalar(select(SavedProperty).where(SavedProperty.student_id==user.id,SavedProperty.property_id==p.id)):
        db.add(SavedProperty(student_id=user.id,property_id=p.id));db.commit()
    return {'saved':True}

@app.delete('/api/me/saved/{property_id}')
def unsave_property(property_id:int,user:User=Depends(require_user),db:Session=Depends(get_db)):
    s=db.scalar(select(SavedProperty).where(SavedProperty.student_id==user.id,SavedProperty.property_id==property_id))
    if s:db.delete(s);db.commit()
    return {'saved':False}

@app.get('/api/admin/summary')
def summary(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return {'properties':db.scalar(select(func.count(Property.id))),'published':db.scalar(select(func.count(Property.id)).where(Property.published.is_(True))),'rooms':db.scalar(select(func.count(Room.id)).where(Room.active.is_(True))),'inactive_rooms':db.scalar(select(func.count(Room.id)).where(Room.active.is_(False))),'enquiries':db.scalar(select(func.count(Enquiry.id))),'new_enquiries':db.scalar(select(func.count(Enquiry.id)).where(Enquiry.status=='new'))}

@app.get('/api/admin/properties')
def admin_properties(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [prop_json(p,True,staff=True) for p in db.scalars(select(Property).order_by(Property.id.desc())).all()]

def _serialize_data(model):
    return model.model_dump(mode='json',exclude={'edit_version','parent_edit_version','room_price_updates'})

def _as_db(model):
    data=model.model_dump(exclude={'edit_version','parent_edit_version','room_price_updates'})
    if isinstance(model,PropertyInput):
        data['offers']=[o.model_dump(mode='json',exclude_none=True) for o in model.offers]
        for key in ('policies','payment_policies','faq','landmarks'):
            data[key]=[o.model_dump(exclude_none=True) for o in getattr(model,key)]
    if isinstance(model,RoomInput):data['tenancies']=[t.model_dump(mode='json') for t in model.tenancies]
    return data


# These are safe, site-wide headings and CTA labels, never property facts,
# pricing, verification claims, or property-specific descriptions.
SHARED_COPY_KEYS={
    'hero.room_cta','hero.enquiry_cta','overview.title','about.room_guide_title',
    'about.rooms_cta_label','tours.title','amenities.title','rooms.title',
    'rules.title','payments.title','floorplan.title','floorplan.card_title',
    'floorplan.cta_label','neighbourhood.title','neighbourhood.cta_label',
    'faqs.title','location.title','location.cta_label','reviews.title',
}

class CmsDefaultsInput(BaseModel):
    version:int=Field(ge=0)
    static_sections:list[str]=Field(default_factory=list,max_length=16)
    shared_copy:dict[str,str]=Field(default_factory=dict)
    section_order:list[str]|None=None

    @field_validator('section_order')
    @classmethod
    def check_layout(cls,value):return validate_layout(value) if value is not None else None

    @field_validator('static_sections')
    @classmethod
    def validate_sections(cls,value):
        allowed={key for key,_ in SECTIONS}
        if len(set(value))!=len(value) or not set(value)<=allowed:
            raise ValueError('Invalid or duplicate sections')
        return value

    @field_validator('shared_copy')
    @classmethod
    def validate_shared_copy(cls,value):
        if not set(value)<=SHARED_COPY_KEYS:
            raise ValueError('Only approved shared headings and action labels may be configured')
        if any(not v.strip() or len(v)>120 for v in value.values()):
            raise ValueError('Shared labels must contain 1–120 characters')
        return valid_overrides(value)

def _cms_defaults(db):
    record=db.get(CmsDefaults,1)
    return {'version':record.version if record else 0,
            'static_sections':list(record.static_sections) if record else [],
            'shared_copy':dict(record.shared_copy) if record else {},
            'section_order':list(record.section_order or NATIVE_LAYOUT_ORDER) if record else list(NATIVE_LAYOUT_ORDER)}

@app.get('/api/admin/cms/defaults')
def get_cms_defaults(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return {**_cms_defaults(db),
            'sections':[{'id':key,'title':title} for key,title in SECTIONS],
            'shared_fields':[{'key':key,'section':FIELD_BY_KEY[key][0],
                             'label':FIELD_BY_KEY[key][2]} for key in sorted(SHARED_COPY_KEYS)]}

@app.patch('/api/admin/cms/defaults')
def save_cms_defaults(data:CmsDefaultsInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    record=db.get(CmsDefaults,1)
    payload={'static_sections':data.static_sections,'shared_copy':data.shared_copy,'section_order':data.section_order if data.section_order is not None else _cms_defaults(db)['section_order'],'version':data.version+1}
    if record is None and data.version==0:
        db.add(CmsDefaults(id=1,**payload))
    else:
        changed=db.execute(update(CmsDefaults).where(CmsDefaults.id==1,CmsDefaults.version==data.version).values(**payload))
        if not changed.rowcount:raise HTTPException(409,'Defaults changed. Reload before saving.')
    # Refresh linked drafts only; their approved public snapshots remain unchanged.
    for binding in db.scalars(select(SharedBinding).order_by(SharedBinding.property_id)).all():
        if not set(binding.keys)<=set(data.shared_copy):
            raise HTTPException(409,'Unlink shared fields before removing their defaults')
        p=db.scalar(select(Property).where(Property.id==binding.property_id).with_for_update())
        if p is None or p.archived:continue
        next_copy={**(p.content_overrides or {}),**{key:data.shared_copy[key] for key in binding.keys}}
        if next_copy!=p.content_overrides:
            p.content_overrides=next_copy;p.edit_version+=1
    log(db,user,'cms.defaults.update','1')
    try:db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,'Defaults changed. Reload before saving.')
    return get_cms_defaults(user,db)


class SharedBindingInput(BaseModel):
    edit_version:int=Field(ge=1)
    defaults_version:int=Field(ge=0)
    keys:list[str]=Field(default_factory=list,max_length=19)

@app.get('/api/admin/cms/shared-usage')
def shared_usage(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    bindings={b.property_id:b.keys for b in db.scalars(select(SharedBinding)).all()}
    return [{'id':p.id,'name':p.name,'edit_version':p.edit_version,'published':p.published,'keys':bindings.get(p.id,[])}
            for p in db.scalars(select(Property).where(Property.archived.is_(False)).order_by(Property.name)).all()]

@app.patch('/api/admin/cms/shared-usage/{id}')
def update_shared_binding(id:int,data:SharedBindingInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    config=db.scalar(select(CmsDefaults).where(CmsDefaults.id==1).with_for_update())
    defaults=config.shared_copy if config else {}
    if (config.version if config else 0)!=data.defaults_version:raise HTTPException(409,'Shared content changed. Reload before linking.')
    if len(set(data.keys))!=len(data.keys) or not set(data.keys)<=set(defaults):raise HTTPException(422,'Choose configured shared fields')
    p=db.scalar(select(Property).where(Property.id==id).with_for_update())
    if not p or p.archived:raise HTTPException(404,'Property not found')
    if p.edit_version!=data.edit_version:raise HTTPException(409,'Property changed. Reload before linking.')
    binding=db.get(SharedBinding,id)
    if data.keys:
        if binding:binding.keys=sorted(data.keys)
        else:db.add(SharedBinding(property_id=id,keys=sorted(data.keys)))
        p.content_overrides={**(p.content_overrides or {}),**{k:defaults[k] for k in data.keys}}
    elif binding:db.delete(binding)
    p.edit_version+=1
    log(db,user,'cms.shared.link',str(id));db.commit()
    return {'id':p.id,'name':p.name,'edit_version':p.edit_version,'published':p.published,'keys':sorted(data.keys)}

REFERENCE_LAYOUTS={
    'property':{'filename':'property-reference-20261129.html','name':'Listing Page 2','source_sha':'7f0e9f5e6841806325487f4a814de5d13e36dae6',
                'sections':['Gallery','Property identity','About','Offers','Amenities','Location','Ambassadors','Rooms','House rules','Payment & fees','FAQs','Reviews','Similar properties','Enquiry rail']},
    'archive':{'filename':'archive-latest.html','name':'Listing Archive','source_sha':'55bb3fbfd70ec41ab764549649fb5f6b20e0cee5',
               'sections':['Hero','Search and filters','Property cards','Guidance rail','Comparison controls']},
}
REFERENCE_CSP="default-src 'none'; img-src data: https:; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; form-action 'none'; base-uri 'none'; object-src 'none'; frame-src 'none'; script-src 'none'"

@app.get('/api/template-assets/listing2/{index}')
def approved_listing2_photo(index:int):
    try:raw=listing2_photo(index)
    except (ValueError,IndexError):raise HTTPException(404,'Template photo not found')
    return Response(raw,media_type='image/webp',headers={'Cache-Control':'public,max-age=3600','X-Content-Type-Options':'nosniff'})

@app.get('/api/admin/cms/reference-layouts')
def reference_layouts(_:User=Depends(require_admin)):
    return [{'id':key,'name':item['name'],'source_sha':item['source_sha'],'sections':item['sections']}
            for key,item in REFERENCE_LAYOUTS.items()]

@app.get('/api/admin/cms/reference-layouts/{kind}',response_class=HTMLResponse)
def reference_layout(kind:str,_:User=Depends(require_admin)):
    if kind not in REFERENCE_LAYOUTS:raise HTTPException(404,'Unknown reference layout')
    item=REFERENCE_LAYOUTS[kind]
    source=Path(__file__).with_name('cms_references')/item['filename']
    soup=BeautifulSoup(source.read_text(encoding='utf-8'),'html.parser')
    for node in soup.select('script,iframe,object,embed,base,meta[http-equiv]'):node.decompose()
    for node in soup.find_all(True):
        for attr in list(node.attrs):
            if attr.lower().startswith('on') or attr in ('action','formaction','srcdoc','target'):
                node.attrs.pop(attr,None)
        if node.name=='a' and not str(node.get('href','')).startswith('#'):
            node.attrs.pop('href',None)
    if soup.head:
        policy=soup.new_tag('meta',attrs={'http-equiv':'Content-Security-Policy','content':REFERENCE_CSP})
        soup.head.insert(0,policy)
    return HTMLResponse(str(soup),headers={'Cache-Control':'no-store','X-Robots-Tag':'noindex, nofollow','Content-Security-Policy':REFERENCE_CSP+'; sandbox'})

class NewPropertyDraft(BaseModel):
    name: str = Field(min_length=3, max_length=220)
    use_listing2_template: bool = False
    clean_start: bool = False
    copy_layout_id: int | None = Field(default=None,ge=1)

@app.post('/api/admin/properties/draft',status_code=201)
def create_property_draft(data:NewPropertyDraft,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    """Create an unpublished property page with only a name."""
    name=data.name.strip()
    if len(name)<3:raise HTTPException(422,'Page name must contain at least 3 characters')
    base=slugify(name)
    if not base:raise HTTPException(422,'Enter a valid page name')
    candidate=base
    suffix=2
    while db.scalar(select(Property.id).where(Property.slug==candidate)):
        candidate=base[:213]+'-'+str(suffix)
        suffix+=1
        if suffix>9999:raise HTTPException(409,'Too many pages with this name')
    config=_cms_defaults(db)
    page=Property(name=name,slug=candidate,city='',country='United Kingdom',
                  description='',published=False,archived=False,noindex=True,
                  static_sections=config['static_sections'],content_overrides=config['shared_copy'],section_order=config['section_order'])
    if data.clean_start or data.copy_layout_id:
        page.content_overrides={**(page.content_overrides or {}),'listing.clean_start':'1'}
        page.static_sections=[]
        if data.copy_layout_id:
            source=db.get(Property,data.copy_layout_id)
            if not source:raise HTTPException(404,'Source listing not found')
            page.section_order=list(source.section_order or NATIVE_LAYOUT_ORDER)
            page.visual_styles=dict(source.visual_styles or {})
            page.content_overrides={**page.content_overrides,**{k:v for k,v in (source.content_overrides or {}).items() if k in SHARED_COPY_KEYS}}
    elif data.use_listing2_template:
        page.name='iQ Kingston'
        for key,value in listing2_sample().items():setattr(page,key,{**(page.content_overrides or {}),**value} if key=='content_overrides' else value)
        page.is_demo=True
    db.add(page);db.flush()
    if data.use_listing2_template and not data.clean_start and not data.copy_layout_id:
        for sample in listing2_room_samples():
            db.add(Room(property_id=page.id,**_as_db(RoomInput(**sample))))
    log(db,user,'property.draft.create',str(page.id));db.commit();db.refresh(page)
    return prop_json(page,True,staff=True)

class BulkListingInput(BaseModel):
    csv_text:str=Field(min_length=1,max_length=200000)
    copy_layout_id:int|None=Field(default=None,ge=1)
    preview:bool=True

@app.post('/api/admin/properties/bulk-draft')
def bulk_property_drafts(data:BulkListingInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    """Validate an entire batch before writing; no existing listing is modified."""
    columns={'name':220,'city':120,'country':90,'address':500,'postcode':30,'university':180,'description':10000,'slug':220,'seo_title':250,'meta_description':400}
    try:
        reader=csv.DictReader(io.StringIO(data.csv_text.lstrip('\ufeff')),strict=True)
        if not reader.fieldnames:raise HTTPException(422,'CSV must contain a header row')
        names=[h.strip().lower() for h in reader.fieldnames]
        if len(names)!=len(set(names)) or not {'name','city'}<=set(names) or not set(names)<=set(columns):
            raise HTTPException(422,'Use unique supported column names, including name and city')
        reader.fieldnames=names
        rows=[]
        for raw in reader:
            if None in raw or any(v is None for v in raw.values()):raise HTTPException(422,f'CSV row {reader.line_num}: column count does not match header')
            values={k:v.strip() for k,v in raw.items()}
            if not any(values.values()):continue
            rows.append((reader.line_num,values))
            if len(rows)>100:raise HTTPException(422,'Import a maximum of 100 listings per batch')
    except csv.Error as exc:raise HTTPException(422,'Invalid CSV: '+str(exc))
    if not rows:raise HTTPException(422,'Add at least one property row')
    source=db.get(Property,data.copy_layout_id) if data.copy_layout_id else None
    if data.copy_layout_id and not source:raise HTTPException(404,'Source listing not found')
    existing=db.execute(select(Property.name,Property.city,Property.country,Property.slug)).all()
    used={r.slug for r in existing}
    identities={(r.name.strip().casefold(),r.city.strip().casefold(),r.country.strip().casefold()) for r in existing}
    config=_cms_defaults(db)
    prepared=[]
    for line,values in rows:
        def invalid(message):raise HTTPException(422,f'CSV row {line}: {message}')
        for key,value in values.items():
            if len(value)>columns[key]:invalid(key+' is too long')
        name=values['name'];city=values['city'];country=values.get('country') or 'United Kingdom'
        if len(name)<3 or len(city)<2:invalid('Property name and city are required')
        identity=(name.casefold(),city.casefold(),country.casefold())
        if identity in identities:invalid('This property already exists or is duplicated in this batch')
        identities.add(identity)
        explicit=values.get('slug','')
        base=slugify(explicit or (name+' '+city))[:220].strip('-')
        if not base:invalid('Invalid URL slug')
        candidate=base
        if explicit and candidate in used:invalid('URL slug already exists')
        suffix=2
        while candidate in used:
            candidate=base[:213]+'-'+str(suffix);suffix+=1
        used.add(candidate)
        prepared.append({**{k:v for k,v in values.items() if k not in ('slug','country')},'country':country,'slug':candidate})
    if data.preview:return {'count':len(prepared),'rows':prepared,'created':False}
    result=[]
    try:
        for values in prepared:
            copy={**config['shared_copy'],'listing.clean_start':'1'}
            if source:copy.update({k:v for k,v in (source.content_overrides or {}).items() if k in SHARED_COPY_KEYS})
            page=Property(**values,content_overrides=copy,visual_styles=dict(source.visual_styles or {}) if source else {},
                          section_order=list(source.section_order or NATIVE_LAYOUT_ORDER) if source else list(config['section_order']),
                          static_sections=[],published=False,archived=False,is_demo=False,noindex=True)
            db.add(page);db.flush()
            log(db,user,'property.draft.create',str(page.id))
            result.append({'id':page.id,'name':page.name,'city':page.city,'slug':page.slug})
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,'A listing changed during import. Validate the batch again.')
    return {'count':len(result),'rows':result,'created':True}

@app.post('/api/admin/properties',status_code=201)
def add_property(data:PropertyInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    if data.room_price_updates:raise HTTPException(422,'Create the listing and room records before updating linked prices')
    if data.published:raise HTTPException(422,'Save a draft, add rooms, then publish after completing the checklist')
    d=_as_db(data);d['slug']=slugify(d['slug'] or d['name'])
    if not d['slug']:raise HTTPException(422,'Invalid slug')
    if db.scalar(select(Property).where(Property.slug==d['slug'])):raise HTTPException(409,'Slug already in use')
    config=_cms_defaults(db)
    if 'static_sections' not in data.model_fields_set:d['static_sections']=config['static_sections']
    if 'section_order' not in data.model_fields_set:d['section_order']=config['section_order']
    d['content_overrides']={**config['shared_copy'],**d['content_overrides']}
    p=Property(**d);db.add(p);db.flush();log(db,user,'property.create',str(p.id));db.commit();db.refresh(p)
    return prop_json(p,True,staff=True)

@app.patch('/api/admin/properties/{id}')
def update_property(id:int,data:PropertyInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Listing not found')
    if p.archived:raise HTTPException(409,'Restore the property before editing')
    if user.role!='admin' and (p.published or data.published):raise HTTPException(403,'An admin must review published listings')
    if data.edit_version is None:raise HTTPException(428,'Refresh listing: edit_version is required')
    d=_as_db(data);d['slug']=slugify(d['slug'] or d['name'])
    if not d['slug']:raise HTTPException(422,'Invalid slug')
    if db.scalar(select(Property).where(Property.slug==d['slug'],Property.id!=id)):raise HTTPException(409,'Slug already in use')
    if not p.published and data.published:raise HTTPException(422,'Use Publish after completing the listing checklist')
    if p.published and (d['slug']!=p.slug or d['is_demo']):raise HTTPException(409,'Archive the property before changing its public URL or converting it to a demo')
    d['published']=p.published
    binding=db.get(SharedBinding,id)
    if binding:
        for key in binding.keys:
            if (d['content_overrides'] or {}).get(key)!=(p.content_overrides or {}).get(key):
                raise HTTPException(409,'Unlink this shared field in Shared Content before editing it locally: '+key)
    for key in ('payment_policies','ambassadors','section_order'):
        if key not in data.model_fields_set:d.pop(key,None)
    locked=set(p.static_sections or []) & set(d.get('static_sections',[]))
    for section,key in (('payments','payment_policies'),('ambassadors','ambassadors')):
        if section in locked and key in d and d[key]!=getattr(p,key):raise HTTPException(409,'Unlock '+section+' before editing')
    if 'visual_styles' not in data.model_fields_set:d.pop('visual_styles',None)
    if 'custom_layers' not in data.model_fields_set:d.pop('custom_layers',None)
    if 'custom_layers' in d:
        locked=set(p.static_sections or []) & set(d.get('static_sections',[]))
        before=[b for b in (p.custom_layers or []) if b['section'] in locked]
        after=[b for b in d['custom_layers'] if b['section'] in locked]
        if before!=after:raise HTTPException(409,'Unlock the section before changing its custom layers')
    previous_static=set(p.static_sections or [])
    d['edit_version']=data.edit_version+1
    updated=db.execute(update(Property).where(Property.id==id,Property.edit_version==data.edit_version).values(**d))
    if not updated.rowcount:db.rollback();raise HTTPException(409,'This page was changed by another user. Reload before saving.')
    if data.room_price_updates:
        if 'rooms' in previous_static & set(data.static_sections):
            db.rollback();raise HTTPException(409,'Unlock rooms before editing prices')
        seen=set()
        for entry in data.room_price_updates:
            if entry.id in seen:
                db.rollback();raise HTTPException(422,'Duplicate room price update')
            seen.add(entry.id)
            changed=db.execute(update(Room).where(Room.id==entry.id,Room.property_id==id,Room.edit_version==entry.edit_version).values(price=entry.price,edit_version=entry.edit_version+1))
            if not changed.rowcount:
                db.rollback();raise HTTPException(409,'Room changed or does not belong to this listing. Reload before saving.')
            log(db,user,'room.price.update',str(entry.id))
    log(db,user,'property.update',str(id));db.commit();db.expire_all()
    return prop_json(db.get(Property,id),True,staff=True)

@app.post('/api/admin/properties/{id}/rooms',status_code=201)
def add_room(id:int,data:RoomInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(Property,id)
    if not p or p.archived:raise HTTPException(404,'Listing not found')
    if 'rooms' in (p.static_sections or []):raise HTTPException(409,'Unlock Rooms & pricing before adding rooms')
    if p.published and user.role!='admin':raise HTTPException(403,'Only administrators can edit published rooms')
    if data.parent_edit_version is None:raise HTTPException(428,'Refresh page: parent_edit_version required')
    changed=db.execute(update(Property).where(Property.id==id,Property.edit_version==data.parent_edit_version).values(edit_version=data.parent_edit_version+1))
    if not changed.rowcount:db.rollback();raise HTTPException(409,'Listing was changed. Reload the page before adding a room.')
    d=_as_db(data)
    r=Room(property_id=id,**d);db.add(r);db.flush();log(db,user,'room.create',str(r.id));db.commit();return room_json(r)

@app.patch('/api/admin/rooms/{id}')
def update_room(id:int,data:RoomInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    r=db.get(Room,id)
    if not r:raise HTTPException(404,'Room not found')
    p=db.get(Property,r.property_id)
    if p.archived:raise HTTPException(403,'Restore the property before editing rooms')
    if 'rooms' in (p.static_sections or []):raise HTTPException(409,'Unlock Rooms & pricing before editing rooms')
    if p.published and user.role!='admin':raise HTTPException(403,'Only administrators can edit published rooms')
    if data.edit_version is None or data.parent_edit_version is None:raise HTTPException(428,'Refresh page: edit versions required')
    changed_parent=db.execute(update(Property).where(Property.id==p.id,Property.edit_version==data.parent_edit_version).values(edit_version=data.parent_edit_version+1))
    if not changed_parent.rowcount:db.rollback();raise HTTPException(409,'Listing changed. Reload before saving room.')
    d=_as_db(data);d['edit_version']=data.edit_version+1
    changed=db.execute(update(Room).where(Room.id==id,Room.edit_version==data.edit_version).values(**d))
    if not changed.rowcount:db.rollback();raise HTTPException(409,'Another editor modified this room. Reload before saving.')
    log(db,user,'room.update',str(id));db.commit();db.expire_all();return room_json(db.get(Room,id))

@app.post('/api/admin/properties/{id}/publish')
def publish_property(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.id==id).with_for_update())
    if not p or p.archived:raise HTTPException(404,'Page not found')
    _require_publish_ready(p,db)
    p.published=True;p.edit_version+=1;p.verified_at=datetime.now(timezone.utc)
    p.published_snapshot=capture_property_snapshot(p);p.published_version=p.edit_version
    log(db,user,'property.publish',str(id));db.commit();return prop_json(p,True,staff=True)

@app.post('/api/admin/properties/{id}/archive')
def archive_property(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    p.archived=True;p.published=False;p.edit_version+=1
    p.published_snapshot=None;p.published_version=None
    log(db,user,'property.archive',str(id));db.commit();return prop_json(p,True,staff=True)

@app.post('/api/admin/properties/{id}/restore')
def restore_property(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    if not p.archived:raise HTTPException(409,'Only archived properties can be restored')
    p.archived=False;p.published=False;p.edit_version+=1
    p.published_snapshot=None;p.published_version=None
    log(db,user,'property.restore',str(id));db.commit();return prop_json(p,True,staff=True)

_RESET_EVENT='cms.listing_draft_reset.20261129'
_RESET_CUTOFF=datetime(2026,11,29,13,45,tzinfo=timezone.utc)

def _delete_unlinked_property(db,p,user):
    room_ids=select(Room.id).where(Room.property_id==p.id)
    linked=db.scalar(select(Enquiry.id).where(or_(Enquiry.property_id==p.id,Enquiry.room_id.in_(room_ids))).limit(1))
    saved=db.scalar(select(SavedProperty.id).where(SavedProperty.property_id==p.id).limit(1))
    if linked or saved:raise HTTPException(409,'This listing has enquiries or student saves. Archive it to preserve those records.')
    # Delete dependent rows before the parent, including production FK constraints.
    binding=db.get(SharedBinding,p.id)
    if binding:db.delete(binding);db.flush()
    log(db,user,'property.delete',str(p.id))
    db.delete(p)
    db.flush()

def _reset_old_listing_drafts():
    """One-time authorized cleanup of the two existing test drafts shown in the dashboard.
    Match exact slugs, unpublished state and pre-request timestamp; never delete live or linked records.
    The audit marker and deletes commit atomically and prevent repeat cleanup on restart.
    """
    with SessionLocal() as db:
        admin=db.scalar(select(User).where(User.email==ADMIN_EMAIL.lower(),User.role=='admin').with_for_update())
        if not admin:return
        if db.scalar(select(Audit.id).where(Audit.event==_RESET_EVENT).limit(1)):return
        rows=db.scalars(select(Property).where(Property.slug.in_(['page-1','page-2']),Property.published.is_(False),Property.updated_at<=_RESET_CUTOFF).with_for_update()).all()
        removed=0
        skipped=0
        for p in rows:
            try:
                with db.begin_nested():_delete_unlinked_property(db,p,admin)
                removed+=1
            except (HTTPException,IntegrityError):skipped+=1
        log(db,admin,_RESET_EVENT,f'removed={removed};skipped={skipped}')
        db.commit()


_SOUTHALL_REFERENCE_EVENT='cms.southall_reference_draft.20261129'

def _create_southall_reference_draft():
    """One-time, explicitly requested private rendering fixture on the Accom dashboard.
    Never overwrite a record, publish, recreate a deleted draft, or enable demo login.
    """
    if APP_ENVIRONMENT!='production' or PUBLIC_SITE_URL!='https://dashboard.skillsalazar.com':
        return
    source=''
    photos=[
        'https://andsoul.com/cache/image/xlarge/2026/03/2639f1f72b5b023428a9118239acc579.png',
        'https://andsoul.com/cache/image/xlarge/2025/11/42add3929f244f09f3c7eae2f2137070.jpg',
        'https://andsoul.com/cache/image/xlarge/2026/03/592b77fb6fbaa72ba3643aa7019e7629.png',
        'https://andsoul.com/cache/image/xlarge/2025/11/8e53af1d3f2ab4e8db88a2e3def96b27.png',
        'https://andsoul.com/cache/image/xlarge/2026/06/31d843c1e19da045654afbf8832b870b.png',
    ]
    # Rates and dates are captured reference values, NOT available offers.
    rooms=[
        ('Nomad','En suite','9–12 m²; compact private room, private bathroom, shared kitchen.',243,16,243,'2027-03-14','2027-04-22',None,'Shared kitchen','nomad'),
        ('Nook','Apartment','9–13 m²; private room, bathroom and kitchenette.',285,34,268,'2027-07-18','2027-08-26',None,'Private kitchenette','snug'),
        ('Cosy','Apartment','12–15 m²; private room with bathroom and kitchenette.',318,34,318,'2027-07-18','2027-08-26',None,'Private kitchenette','Cosy'),
        ('Spacious','Apartment','15–20 m²; larger private room and kitchenette.',329,34,329,'2027-07-18','2027-08-26',None,'Private kitchenette','spacious'),
        ('Deluxe','Apartment','25 m²; large private room with bathroom and kitchenette.',369,34,369,'2027-07-18','2027-08-26',25,'Private kitchenette','deluxe'),
    ]
    def pairs(rows):
        return [{'question':q,'answer':a,'popup':a+' Confirm the full terms with the accommodation provider before booking.'} for q,a in rows]
    amenities=[
        ('Daily breakfast','bills','Bills included','coffee'),('Wi-Fi','bills','Bills included','wifi'),
        ('Access to shared spaces','bills','Bills included','users'),('Events','bills','Bills included','clock'),
        ('Room maintenance','bills','Bills included','check'),('24/7 concierge','bills','Bills included','users'),
        ('Council tax','bills','Bills included','check'),
        ('Gym','special','Fitness & recreation','dumbbell'),('Wild spa','special','Fitness & recreation','check'),
        ('Sauna & ice baths','special','Fitness & recreation','check'),('Yoga & movement classes','special','Fitness & recreation','check'),
        ('Communal kitchen','common','Shared community','check'),('24/7 coworking space','common','Shared community','check'),
        ('On-site cafe','common','Shared community','coffee'),('Event spaces','common','Shared community','check'),
        ('Meeting rooms','common','Shared community','check'),('Regular events','common','Shared community','clock'),
        ('Artist-in-residence programme','common','Fitness & recreation','check'),('Recording & podcast studio','common','Fitness & recreation','check'),
        ('CCTV','common','Security','check'),('Fob access','common','Security','check'),
        ('24/7 security','common','Security','check'),('Pets not allowed','common','House rules','check'),
        ('Laundry facilities (paid)','common','Shared community','check'),
    ]
    with SessionLocal() as db:
        admin=db.scalar(select(User).where(User.email==ADMIN_EMAIL.lower(),User.role=='admin').with_for_update())
        if not admin:return
        if db.scalar(select(Audit.id).where(Audit.event==_SOUTHALL_REFERENCE_EVENT).limit(1)):return
        slug='southall-and-soul-reference-draft'
        existing=db.scalar(select(Property).where(Property.slug==slug))
        if existing:
            log(db,admin,_SOUTHALL_REFERENCE_EVENT,'skipped existing draft id='+str(existing.id))
            db.commit()
            return
        config=_cms_defaults(db)
        data=PropertyInput(
            name='Southall And Soul, London',slug=slug,city='London',country='United Kingdom',
            address='27 Uxbridge Rd, Hayes',postcode='UB4 0UG',university='Uxbridge College – Hayes Campus',
            description='A West London co-living residence between Hayes and Southall, with furnished private rooms, shared work and social spaces, fitness facilities and a wellness-focused community. Contact our team for current availability and booking terms.',
            highlights=['Bills included','Wellness & gym','Flexible tenancy','Coworking space','Daily breakfast'],
            highlight_descriptions=['Utilities and broadband are listed as included.','Gym, sauna, ice baths and movement classes.','Ask our team about available tenancy dates.','Shared workspaces and meeting rooms.','Breakfast is listed as included.'],
            amenities=[row[0] for row in amenities],
            content_overrides={**config['shared_copy'],'listing.clean_start':'1','amenities.meta':json.dumps([{'name':n,'category':cat,'group':grp,'icon':icon,'popup_only':i>=13} for i,(n,cat,grp,icon) in enumerate(amenities)])},
            gallery=[{'url':url,'alt':rooms[i][0]+' room – room photograph','category':'Rooms','layout':'large' if i==0 else 'regular'} for i,url in enumerate(photos)],
            policies=pairs([
                ('No Visa No Pay','Visa-related cancellation may be available subject to eligibility and supporting documents. Confirm the full terms with our team.'),
                ('No Place No Pay','Place-related cancellation may be available subject to eligibility. Ask our team to confirm the full terms.'),
                ('Delayed arrivals & travel restrictions','Contact the provider with supporting documents if travel restrictions affect arrival.'),
                ('Course cancellation or deferral','Contact the provider and supply updated university documentation.'),
                ('Room allocation','Room and location preferences may be requested, subject to allocation.'),
                ('Check-in guide','Check-in guidance is expected approximately 2–4 weeks before move-in; confirm with our team.'),
                ('Renewal & early check-in','Requests are subject to provider confirmation and availability.'),
                ('Guest policy','Confirm the full visitor policy before arranging guests.'),
                ('Smoking','No smoking inside the building.'),
                ('Minimum age','Residents must be at least 18 at move-in; confirm eligibility with our team.'),
                ('Student eligibility','Contact our team to confirm student eligibility and accommodation requirements.'),
            ]),
            payment_policies=pairs([
                ('Additional fees','Laundry: £2.50 per wash and £1.50 per dry, subject to confirmation.'),
                ('Booking deposit','Ask our team to confirm the booking deposit before making payment.'),
                ('Security deposit','The security deposit depends on the tenancy agreement. Ask our team to confirm the amount.'),
                ('Guarantor requirement','Ask our team to confirm guarantor requirements before booking.'),
                ('Payment in instalments','Ask our team about semester bookings and the available payment schedule.'),
                ('Payment method','Online payments and UK bank direct debit are listed; verify accepted methods.'),
            ]),
            offers=[{'title':'Check current offers','description':'Speak to the Accom by Emlen team about available offers and eligibility.','icon':'tag','more':False}],
            landmarks=[{'name':n,'detail':d,'category':'Universities & education'} for n,d in [
                ('Uxbridge College – Hayes Campus','1.0 mi'),('Regent College London – Southall','1.1 mi'),('Rosedale College','1.8 mi'),('Bishopshalt School','3.4 mi'),('Brunel University','3.9 mi'),('West Thames College','4.9 mi'),('University of West London – Brentford Campus','4.7 mi')]],
            faq=pairs([
                ('Am I expected to contribute time to the community?','Community participation is optional and residents are encouraged to take part in community life.'),
                ('Which room types are available?','Nomad, Nook, Cosy, Spacious and Deluxe are shown; current availability must be confirmed.'),
                ('Which facilities are included?','Wellness facilities, workspaces, utilities, Wi-Fi and breakfast are listed; confirm current inclusions with our team.'),
                ('Can I host events?','Confirm event-space booking and guest rules directly with the provider.'),
                ('Is dual occupancy available?','Ask the provider which room and agreement permit two occupants.'),
                ('How is accessibility supported?','Ask the provider about individual accessibility needs before booking.'),
                ('What is the minimum stay?','Ask our team about 16- and 34-week tenancy options and current minimum stays.'),
            ]),
            review_score=None,review_count=None,review_source_url='',
            seo_title='Southall And Soul, London | Accom by Emlen',
            meta_description='Explore Southall And Soul in Hayes, London, with private rooms, shared coworking and wellness amenities. Check room types and booking terms.',
            noindex=True,nofollow=True,is_demo=True,published=False,static_sections=[],section_order=config['section_order'],
        )
        page=Property(**_as_db(data));db.add(page);db.flush()
        for i,(name,typ,details,price,weeks,weekly,end_a,end_b,size,kitchen,route) in enumerate(rooms):
            room=RoomInput(name=name,room_type=typ,details=details,size_sqm=size,kitchen=kitchen,bathroom='Private bathroom',
                price=price,currency='GBP',price_period='week',availability='enquire',source_url=source,
                image_url=photos[i],image_alt=name+' room – room photograph',tenancies=[
                    {'weeks':weeks,'start':'2026-11-23','end':end_a,'weekly':weekly,'availability':'Confirm availability','illustrative':True},
                    {'weeks':weeks,'start':'2027-01-01','end':end_b,'weekly':weekly,'availability':'Confirm availability','illustrative':True},
                ])
            db.add(Room(property_id=page.id,**_as_db(room)))
        log(db,admin,_SOUTHALL_REFERENCE_EVENT,'created unpublished reference draft id='+str(page.id))
        db.commit()


_SOUTHALL_BRAND_EVENT='cms.southall_brand_cleanup.20261130'

def _clean_southall_reference_copy():
    """One-time correction of the specifically requested private reference draft.
    Preserve unrelated listings and any independently edited fields.
    """
    if APP_ENVIRONMENT!='production' or PUBLIC_SITE_URL!='https://dashboard.skillsalazar.com':return
    with SessionLocal() as db:
        admin=db.scalar(select(User).where(User.email==ADMIN_EMAIL.lower(),User.role=='admin').with_for_update())
        if not admin or db.scalar(select(Audit.id).where(Audit.event==_SOUTHALL_BRAND_EVENT).limit(1)):return
        p=db.scalar(select(Property).where(Property.slug=='southall-and-soul-reference-draft',Property.published.is_(False),Property.is_demo.is_(True)).with_for_update())
        if not p:return
        mapping={" (Amber classification)":"","Amber lists a conditional visa-related cancellation policy; eligibility and documentary requirements must be confirmed.":"Visa-related cancellation may be available subject to eligibility and supporting documents. Confirm the full terms with our team.","Amber lists a conditional place-related cancellation policy; full eligibility is not visible in the supplied capture.":"Place-related cancellation may be available subject to eligibility. Ask our team to confirm the full terms.","The Amber capture contains inconsistent eligibility statements; confirm directly with AndSoul.":"Contact our team to confirm student eligibility and accommodation requirements.","Amber reference lists a £500 booking deposit; not verified for Accom.":"Ask our team to confirm the booking deposit before making payment.","Reference voucher offer – unverified":"Check current offers","The Amber screenshot advertises a £500 voucher for a six-month stay. This is not an Accom offer and must not be published without approval.":"Speak to the Accom by Emlen team about available offers and eligibility.","Reference draft only; booking terms, availability and media rights require approval.":"Contact our team for current availability and booking terms.","Example tenancy dates from the supplied listing.":"Ask our team about available tenancy dates.","Reference only – confirm availability":"Confirm availability","The reference mentions guidance approximately 2–4 weeks before move-in.":"Check-in guidance is expected approximately 2–4 weeks before move-in; confirm with our team.","The reference mentions one month; actual deposit depends on the agreement.":"The security deposit depends on the tenancy agreement. Ask our team to confirm the amount.","Reference states guarantors are not accepted; confirm with the provider.":"Ask our team to confirm guarantor requirements before booking.","The reference mentions a single semester; exact payment schedule is not visible.":"Ask our team about semester bookings and the available payment schedule.","Residents must be at least 18 at move-in according to the reference.":"Residents must be at least 18 at move-in; confirm eligibility with our team.","The reference states participation is optional and members are encouraged to take part in community life.":"Community participation is optional and residents are encouraged to take part in community life.","The captured listing shows 16- and 34-week examples; confirm current minimum stays.":"Ask our team about 16- and 34-week tenancy options and current minimum stays.","The provider lists wellness facilities, workspaces, utilities, Wi-Fi and breakfast.":"Wellness facilities, workspaces, utilities, Wi-Fi and breakfast are listed; confirm current inclusions with our team.","as shown by the provider.":"subject to confirmation.","indicative provider image; reference only":"room photograph","indicative provider image":"room photograph"}
        def rewrite(value):
            if isinstance(value,str):
                for old,new in mapping.items():value=value.replace(old,new)
                return value
            if isinstance(value,list):return [rewrite(v) for v in value]
            if isinstance(value,dict):return {k:rewrite(v) for k,v in value.items()}
            return value
        changed=False
        for field in ('description','highlights','highlight_descriptions','amenities','policies','payment_policies','faq','offers','gallery','content_overrides'):
            old=getattr(p,field)
            new=rewrite(old)
            if old!=new:setattr(p,field,new);changed=True
        if 'amberstudent.com' in (p.review_source_url or '').lower():
            p.review_source_url='';p.review_score=None;p.review_count=None;changed=True
        for r in p.rooms:
            dirty=False
            if 'amberstudent.com' in (r.source_url or '').lower():
                r.source_url='';dirty=True
            for field in ('details','image_alt','tenancies'):
                old=getattr(r,field);new=rewrite(old)
                if old!=new:setattr(r,field,new);dirty=True
            if dirty:r.edit_version+=1;changed=True
        if changed:p.edit_version+=1
        log(db,admin,_SOUTHALL_BRAND_EVENT,'updated private draft id='+str(p.id))
        db.commit()

@app.delete('/api/admin/properties/{id}')
def delete_property(id:int,edit_version:int=Query(...,ge=1),user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    if p.edit_version!=edit_version:raise HTTPException(409,'Page changed. Refresh before deleting.')
    if p.published:raise HTTPException(409,'Archive the published listing before permanently deleting it.')
    try:
        _delete_unlinked_property(db,p,user)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,'This listing has linked records. Keep it archived instead.')
    return {'deleted':True,'id':id}

@app.get('/api/admin/properties/{id}/preview')
def preview_property(id:int,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Page not found')
    return prop_json(p,True,staff=True)

@app.get('/api/admin/enquiries')
def admin_enquiries(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [{'id':e.id,'property':db.get(Property,e.property_id).name,'property_id':e.property_id,'room_id':e.room_id,'student_id':e.student_id,'name':e.name,'email':e.email,'phone':e.phone,'university':e.university,'move_in_date':e.move_in_date.isoformat() if e.move_in_date else None,'message':e.message,'status':e.status,'assigned_to_id':e.assigned_to_id,'created_at':e.created_at.isoformat()} for e in db.scalars(select(Enquiry).order_by(Enquiry.id.desc())).all()]

@app.patch('/api/admin/enquiries/{id}')
def update_enquiry(id:int,data:EnquiryUpdate,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    e=db.get(Enquiry,id)
    if not e:raise HTTPException(404,'Enquiry not found')
    changes=data.model_fields_set
    if 'assigned_to_id' in changes:
        if data.assigned_to_id is None:e.assigned_to_id=None
        else:
            target=db.get(User,data.assigned_to_id)
            if not target or not target.active or target.role not in ('admin','editor'):raise HTTPException(422,'Assign only to active staff')
            e.assigned_to_id=target.id
    if data.status is not None:
        if data.status=='booked':
            if user.role!='admin' or not data.booking_reference.strip():
                raise HTTPException(403,'Admin confirmation and provider booking reference required to mark as booked')
            e.booking_reference=data.booking_reference.strip()
            e.confirmed_at=datetime.now(timezone.utc)
        e.status=data.status
    log(db,user,'enquiry.update',str(e.id));db.commit();return {'id':e.id,'status':e.status,'assigned_to_id':e.assigned_to_id}

class EnquiryNoteInput(BaseModel):
    message: str = Field(min_length=2,max_length=4000)
@app.get('/api/admin/enquiries/{id}/notes')
def read_enquiry_notes(id:int,_:User=Depends(require_admin),db:Session=Depends(get_db)):
    if not db.get(Enquiry,id):raise HTTPException(404,'Enquiry not found')
    rows=db.scalars(select(EnquiryNote).where(EnquiryNote.enquiry_id==id).order_by(EnquiryNote.created_at)).all()
    return [{'id':r.id,'message':r.message,'created_at':r.created_at.isoformat(),'by':db.get(User,r.actor_id).name} for r in rows]
@app.post('/api/admin/enquiries/{id}/notes',status_code=201)
def add_enquiry_note(id:int,data:EnquiryNoteInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    if not db.get(Enquiry,id):raise HTTPException(404,'Enquiry not found')
    r=EnquiryNote(enquiry_id=id,actor_id=user.id,message=data.message.strip());db.add(r);db.flush();log(db,user,'enquiry.note',str(id));db.commit();return {'id':r.id,'message':r.message}

@app.get('/api/admin/staff')
def staff(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [user_json(u) for u in db.scalars(select(User).where(User.role.in_(['admin','editor']),User.active.is_(True))).all()]

class StaffInput(BaseModel):
    name: str = Field(min_length=2,max_length=150)
    email: EmailStr
    username: str | None = Field(default=None,max_length=40)
    password: str = Field(min_length=12,max_length=128)
    role: Literal['admin','editor'] = 'editor'
@app.post('/api/admin/staff',status_code=201)
def add_staff(data:StaffInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    if db.scalar(select(User).where(User.email==data.email.lower())):raise HTTPException(409,'Email in use')
    username=clean_username(data.username)
    if username and db.scalar(select(User).where(User.username==username)):
        raise HTTPException(409,'Username already taken')
    member=User(name=data.name,email=data.email.lower(),username=username,
                password_hash=ph.hash(data.password),role=data.role,email_verified=True)
    db.add(member);db.flush();log(db,user,'staff.create',str(member.id));db.commit();return user_json(member)
class StaffUpdate(BaseModel):
    active: bool | None = None
    role: Literal['admin','editor'] | None = None
@app.patch('/api/admin/staff/{id}')
def edit_staff(id:int,data:StaffUpdate,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    member=db.get(User,id)
    if not member or member.role not in ('admin','editor'):raise HTTPException(404,'Staff member not found')
    if user.id==id and (data.active is False or data.role=='editor'):raise HTTPException(422,'You cannot remove your own admin access')
    if data.active is not None:member.active=data.active
    if data.role is not None:member.role=data.role
    member.auth_version+=1
    log(db,user,'staff.update',str(id));db.commit();return user_json(member)
@app.get('/api/admin/audit')
def admin_audit(user:User=Depends(require_manager),db:Session=Depends(get_db)):
    rows=db.scalars(select(Audit).order_by(Audit.id.desc()).limit(80)).all()
    return [{'event':a.event,'reference':a.reference,'at':a.created_at.isoformat(),'actor':(db.get(User,a.actor_id).name if db.get(User,a.actor_id) else 'Former staff')} for a in rows]

@app.get('/api/admin/cashback')
def admin_cashback(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [{'id':c.id,'enquiry_id':c.enquiry_id,'amount':float(c.amount) if c.amount is not None else None,'currency':c.currency,'status':c.status,'notes':c.notes} for c in db.scalars(select(Cashback)).all()]

@app.post('/api/admin/cashback',status_code=201)
def create_cashback(data:CashbackInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    if not db.get(Enquiry,data.enquiry_id):raise HTTPException(404,'Enquiry not found')
    if db.scalar(select(Cashback).where(Cashback.enquiry_id==data.enquiry_id)):raise HTTPException(409,'Cashback record exists')
    c=Cashback(**data.model_dump());db.add(c);db.flush();log(db,user,'cashback.create',str(c.id));db.commit();return {'id':c.id,'status':c.status}

@app.patch('/api/admin/cashback/{id}')
def update_cashback(id:int,data:CashbackInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    c=db.get(Cashback,id)
    if not c:raise HTTPException(404,'Record not found')
    if c.enquiry_id!=data.enquiry_id:raise HTTPException(422,'Cannot reassign a cashback to another enquiry')
    for k,v in data.model_dump().items():setattr(c,k,v)
    log(db,user,'cashback.update',str(c.id));db.commit();return {'id':c.id,'status':c.status}


def _seo_page_html(p,preview=False):
    if not preview:p=published_property(p)
    return render_property(p,prop_json(p,detail=True,staff=preview),PUBLIC_SITE_URL,preview=preview)

@app.get('/api/admin/properties/{id}/content-map')
def property_content_map(id:int, layout:str='', user:User=Depends(require_admin), db:Session=Depends(get_db)):
    """Prefill all thirteen visual sections from the actual rendered master."""
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Page not found')
    html=(render_latest(p,prop_json(p,detail=True,staff=True),[],PUBLIC_SITE_URL,preview=True) if layout=='listing2' else render_property(p,prop_json(p,detail=True,staff=True),PUBLIC_SITE_URL,preview=True))
    is_unpublished=not p.published
    return {
        'sections': describe(html),
        'source': 'approved-accom-master',
        'total_sections': len(SECTIONS),
        # Example data is only returned for unpublished pages; it is never
        # written to a property by this read-only endpoint.
        'template_sample': template_sample() if is_unpublished else None,
        'auto_prefill_template': should_autofill_template(p) if is_unpublished else False,
        'template_sample_unverified': True,
        'listing2_sample': listing2_sample() if is_unpublished else None,
        'auto_prefill_listing2': should_prefill_listing2(p) and (p.content_overrides or {}).get('listing.clean_start')!='1',
    }


@app.post('/api/admin/properties/{id}/preview-draft',response_class=HTMLResponse)
def preview_unsaved_property(id:int, data:dict, user:User=Depends(require_admin), db:Session=Depends(get_db)):
    """Render the actual approved template with the unsaved editor values.

    This endpoint is for staff only, never writes to the database and always
    disables indexing and public enquiries.
    """
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Page not found')
    if len(json.dumps(data,ensure_ascii=False))>150000:
        raise HTTPException(413,'Preview content is too large')
    html=render_draft(p,data,prop_json(p,detail=True,staff=True),PUBLIC_SITE_URL)
    return HTMLResponse(html,headers={
        'Cache-Control':'no-store',
        'X-Robots-Tag':'noindex, nofollow',
        'Content-Security-Policy':"script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'",
    })


@app.get('/property-v2/{slug}',response_class=HTMLResponse)
def latest_public_property(slug:str,db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.slug==slug,Property.published.is_(True),Property.archived.is_(False),Property.is_demo.is_(False)))
    if not p:raise HTTPException(404,'Listing not found')
    p=published_property(p)
    html=render_latest(p,prop_json(p,detail=True),[_archive_item(x) for x in _catalogue_rows(db)],PUBLIC_SITE_URL)
    return HTMLResponse(html,headers={'Cache-Control':'no-store','X-Robots-Tag':'noindex, follow','Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' https: data:; connect-src 'self'; frame-src https://maps.google.com; base-uri 'none'; object-src 'none'; frame-ancestors 'self'; form-action 'self'"})

@app.get('/api/admin/properties/{id}/latest-preview',response_class=HTMLResponse)
def latest_staff_preview(id:int,_:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Listing not found')
    html=render_latest(p,prop_json(p,detail=True,staff=True),[_archive_item(x) for x in _catalogue_rows(db)],PUBLIC_SITE_URL,preview=True)
    return HTMLResponse(html,headers={'Cache-Control':'no-store','X-Robots-Tag':'noindex, nofollow'})

@app.post('/api/admin/properties/{id}/latest-preview',response_class=HTMLResponse)
def latest_unsaved_preview(id:int,data:dict,standalone:bool=False,_:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Listing not found')
    if len(json.dumps(data,ensure_ascii=False))>150000:raise HTTPException(413,'Preview content is too large')
    transient,snapshot=draft_values(p,data,prop_json(p,detail=True,staff=True))
    html=render_latest(transient,snapshot,[_archive_item(x) for x in _catalogue_rows(db)],PUBLIC_SITE_URL,preview=True,standalone=standalone)
    return HTMLResponse(html,headers={'Cache-Control':'no-store','X-Robots-Tag':'noindex, nofollow'})

@app.get('/archive-assets/property-v2.js')
def latest_property_script():
    return Response((Path(__file__).with_name('cms_references')/'property-v2.js').read_text(encoding='utf-8'),media_type='application/javascript',headers={'Cache-Control':'no-cache','X-Content-Type-Options':'nosniff'})

@app.get('/property/{slug}',response_class=HTMLResponse)
def seo_property(slug:str,preview_token:str|None=None,db:Session=Depends(get_db)):
    p=db.scalar(select(Property).where(Property.slug==slug))
    if not p:return _redirect_or_404(db,'/property/'+slug) if not preview_token else _not_found()
    preview=False
    if preview_token:
        try:
            claim=jwt.decode(preview_token,JWT_SECRET,algorithms=['HS256'])
            user=db.get(User,int(claim['sub']))
            preview=(claim.get('scope')=='accom-property-preview' and claim.get('property_id')==p.id
                and user is not None and user.active and user.role in ('admin','editor')
                and user.auth_version==claim.get('av'))
        except Exception:preview=False
    if not preview and (not p.published or p.archived or published_property(p).is_demo):return _redirect_or_404(db,'/property/'+slug) if not preview_token else _not_found()
    if not preview:p=published_property(p)
    directives=['noindex','nofollow'] if preview else ['noindex' if p.noindex else 'index','nofollow' if p.nofollow else 'follow']+[k for k in ('noarchive','noimageindex','nosnippet') if getattr(p,k,False)]
    # The new scalable Listing Page 2 drafts must publish the same layout that
    # staff edit and preview. Preserve the renderer for older live records.
    native=(p.content_overrides or {}).get('listing.clean_start')=='1'
    html=render_latest(p,prop_json(p,detail=True,staff=preview),[_archive_item(x) for x in _catalogue_rows(db)],PUBLIC_SITE_URL,preview=preview,canonical_live=not preview) if native else _seo_page_html(p,preview)
    return HTMLResponse(html,headers={
       'Cache-Control':'no-store' if preview else 'public, max-age=60',
       'Referrer-Policy':'no-referrer' if preview else 'strict-origin-when-cross-origin',
       'X-Robots-Tag':','.join(directives),
       'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' https: data:; connect-src 'self'; frame-src https://maps.google.com; base-uri 'none'; object-src 'none'; frame-ancestors 'self'; form-action 'self'" if native else "script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'"})

@app.post('/api/admin/properties/{id}/preview-link')
def property_preview_link(id:int,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(Property,id)
    if not p:raise HTTPException(404,'Page not found')
    preview_token=jwt.encode({'sub':str(user.id),'scope':'accom-property-preview',
        'property_id':p.id,'av':user.auth_version,
        'exp':datetime.now(timezone.utc)+timedelta(minutes=5)},JWT_SECRET,algorithm='HS256')
    return {'url':'/property/'+quote(p.slug)+'?preview_token='+quote(preview_token),
        'expires_in_seconds':300}

@app.get('/sitemap.xml',response_class=HTMLResponse)
def sitemap(db:Session=Depends(get_db)):
    pages=[p for p in _catalogue_rows(db) if not p.noindex]
    nodes=''.join(f'<url><loc>{escape(PUBLIC_SITE_URL+"/property/"+quote(p.slug))}</loc></url>' for p in pages)
    editorials=db.scalars(select(EditorialPage).where(EditorialPage.published.is_(True),EditorialPage.archived.is_(False),func.coalesce(EditorialPage.published_noindex,EditorialPage.noindex).is_(False))).all()
    nodes+=''.join(f'<url><loc>{escape(PUBLIC_SITE_URL+"/site/"+quote(p.slug))}</loc></url>' for p in editorials)
    city_keys=sorted({city_slug(p.city) for p in pages if not p.is_demo and city_slug(p.city)})
    if city_keys:nodes+=f'<url><loc>{escape(PUBLIC_SITE_URL+"/listings")}</loc></url>'
    nodes+=''.join(f'<url><loc>{escape(PUBLIC_SITE_URL+"/listings/"+key)}</loc></url>' for key in city_keys)
    return HTMLResponse('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+nodes+'</urlset>',media_type='application/xml')

# SEO management operates only on public CMS namespaces.
_REDIRECT_PATH=re.compile(r'^/(?:property|site|listings)/[a-z0-9][a-z0-9-]{0,239}$')

def _not_found():
    raise HTTPException(404,'Page not found')

def _public_path_exists(db,path):
    if path=='/listings':return True
    if not _REDIRECT_PATH.fullmatch(path):return False
    kind,slug=path.strip('/').split('/')
    if kind=='property':
        p=db.scalar(select(Property).where(Property.slug==slug,Property.published.is_(True),Property.archived.is_(False)))
        return bool(p and not published_property(p).is_demo)
    if kind=='site':
        return db.scalar(select(EditorialPage.id).where(EditorialPage.slug==slug,EditorialPage.published.is_(True),EditorialPage.archived.is_(False))) is not None
    return any(city_slug(p.city)==slug for p in _catalogue_rows(db))

def _redirect_or_404(db,path):
    if _REDIRECT_PATH.fullmatch(path):
        rule=db.scalar(select(SeoRedirect).where(SeoRedirect.source==path,SeoRedirect.active.is_(True)))
        if rule and _public_path_exists(db,rule.destination):
            return RedirectResponse(rule.destination,status_code=rule.status_code,headers={'Cache-Control':'no-store'})
    return _not_found()

def _redirect_info(db,rule):
    return {'id':rule.id,'source':rule.source,'destination':rule.destination,'status_code':rule.status_code,
            'active':rule.active,'version':rule.version,'source_live':_public_path_exists(db,rule.source),
            'destination_live':_public_path_exists(db,rule.destination)}

class RedirectInput(BaseModel):
    source:str=Field(max_length=280)
    destination:str=Field(max_length=280)
    status_code:Literal[301,302]=301
    active:bool=True
    version:int|None=Field(default=None,ge=1)

def _validate_redirect(db,data,id=None):
    if not _REDIRECT_PATH.fullmatch(data.source) or not (data.destination=='/listings' or _REDIRECT_PATH.fullmatch(data.destination)):
        raise HTTPException(422,'Use an exact internal /property/, /site/ or /listings/ path')
    if data.source==data.destination:raise HTTPException(422,'Source and destination must differ')
    if _public_path_exists(db,data.source):raise HTTPException(409,'The source is a published page. Archive it before redirecting.')
    if not _public_path_exists(db,data.destination):raise HTTPException(422,'Destination must be an existing published page')
    conflict=db.scalar(select(SeoRedirect).where(SeoRedirect.source==data.source))
    if conflict and conflict.id!=id:raise HTTPException(409,'Redirect source already exists')

@app.get('/api/admin/seo/redirects')
def seo_redirects(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [_redirect_info(db,r) for r in db.scalars(select(SeoRedirect).order_by(SeoRedirect.id.desc())).all()]

@app.post('/api/admin/seo/redirects',status_code=201)
def add_seo_redirect(data:RedirectInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    _validate_redirect(db,data)
    rule=SeoRedirect(**data.model_dump(exclude={'version'}))
    db.add(rule)
    try:
        db.flush();log(db,user,'seo.redirect.create',str(rule.id));db.commit()
    except IntegrityError:
        db.rollback();raise HTTPException(409,'Redirect source already exists')
    return _redirect_info(db,rule)

@app.patch('/api/admin/seo/redirects/{id}')
def update_seo_redirect(id:int,data:RedirectInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    rule=db.scalar(select(SeoRedirect).where(SeoRedirect.id==id).with_for_update())
    if not rule:raise HTTPException(404,'Redirect not found')
    if data.version!=rule.version:raise HTTPException(409,'Redirect changed. Reload before editing.')
    # A stale rule can always be disabled, even if its destination was archived.
    if data.active or data.source!=rule.source or data.destination!=rule.destination:_validate_redirect(db,data,id)
    for k,v in data.model_dump(exclude={'version'}).items():setattr(rule,k,v)
    rule.version+=1
    try:
        log(db,user,'seo.redirect.update',str(id));db.commit()
    except IntegrityError:
        db.rollback();raise HTTPException(409,'Redirect source already exists')
    return _redirect_info(db,rule)

@app.delete('/api/admin/seo/redirects/{id}')
def delete_seo_redirect(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    rule=db.get(SeoRedirect,id)
    if not rule:raise HTTPException(404,'Redirect not found')
    db.delete(rule);log(db,user,'seo.redirect.delete',str(id));db.commit()
    return {'deleted':True}

def _seo_metadata(title,description,canonical,robots):
    issues=[]
    if not title.strip():issues.append('Missing SEO title')
    elif len(title)>60:issues.append('Long SEO title')
    if not description.strip():issues.append('Missing meta description')
    elif not 70<=len(description)<=160:issues.append('Review description length')
    return {'title':title,'description':description,'canonical':canonical,'robots':robots,'issues':issues}

@app.get('/api/admin/seo/status')
def seo_status(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    rows=[]
    for p in db.scalars(select(Property).order_by(Property.name)).all():
        if p.is_demo:continue
        path='/property/'+p.slug
        def meta(v):
            robots=','.join(['noindex' if v.noindex else 'index','nofollow' if v.nofollow else 'follow']+[k for k in ('noarchive','noimageindex','nosnippet') if getattr(v,k,False)])
            return _seo_metadata(v.seo_title or '',v.meta_description or '',v.canonical_override or PUBLIC_SITE_URL+path,robots)
        live=published_property(p) if p.published and not p.archived else None
        rows.append({'id':p.id,'kind':'property','name':p.name,'path':path,'state':'archived' if p.archived else 'published' if live else 'draft',
                     'pending_changes':bool(live and p.edit_version!=p.published_version),'draft':meta(p),'live':meta(live) if live else None,
                     'in_sitemap':bool(live and not live.noindex)})
    for p in db.scalars(select(EditorialPage).order_by(EditorialPage.title)).all():
        path='/site/'+p.slug
        draft=_seo_metadata(p.seo_title or '',p.meta_description or '',PUBLIC_SITE_URL+path,'noindex,nofollow' if p.noindex else 'index,follow')
        live=None
        if p.published and not p.archived:
            html=BeautifulSoup(p.published_html or '', 'html.parser')
            title=html.title.get_text() if html.title else p.seo_title
            desc=html.select_one('meta[name=description]')
            robots=html.select_one('meta[name=robots]')
            live=_seo_metadata(title,desc.get('content','') if desc else p.meta_description,PUBLIC_SITE_URL+path,robots.get('content','') if robots else ('noindex,nofollow' if p.published_noindex else 'index,follow'))
        rows.append({'id':p.id,'kind':'editorial','name':p.title,'path':path,'state':'archived' if p.archived else 'published' if live else 'draft',
                     'pending_changes':bool(live and p.edit_version!=p.published_version),'draft':draft,'live':live,
                     'in_sitemap':bool(live and not (p.published_noindex if p.published_noindex is not None else p.noindex))})
    cities=sorted({city_slug(p.city) for p in _catalogue_rows(db) if not p.noindex and city_slug(p.city)})
    return {'pages':rows,'sitemap_url':PUBLIC_SITE_URL+'/sitemap.xml','robots_url':PUBLIC_SITE_URL+'/robots.txt',
            'indexable_count':sum(row['in_sitemap'] for row in rows)+len(cities)+(1 if cities else 0),'city_count':len(cities)}

@app.get('/robots.txt',response_class=PlainTextResponse)
def robots():
    return f'User-agent: *\nDisallow: /admin\nDisallow: /student\nSitemap: {PUBLIC_SITE_URL}/sitemap.xml\n'


# Approved HTML templates are for editorial pages. Accommodation listings remain
# native structured components so rooms, price filters and enquiries keep working.
_ALLOWED_TAGS={'html','head','body','main','section','article','div','span','h1','h2','h3','h4','h5','h6',
 'p','strong','b','em','i','ul','ol','li','a','img','figure','figcaption','blockquote','br','hr','small','header','footer','nav'}
_ALLOWED_ATTRS={'class','id','alt','title','href','src','role','aria-label'}
def _safe_template(html):
    soup=BeautifulSoup(html,'html.parser')
    for tag in list(soup.find_all(True)):
        if tag.name not in _ALLOWED_TAGS:
            # Remove scripts, styles, forms, embeds and unknown elements entirely.
            tag.decompose()
            continue
        for attr in list(tag.attrs):
            if attr not in _ALLOWED_ATTRS:del tag[attr]
        for attr in ('href','src'):
            if tag.has_attr(attr):
                url=str(tag[attr]).strip()
                if not (url.startswith('/') and not url.startswith('//')) and not re.fullmatch(r'https://[^\s<>"\']+',url):
                    del tag[attr]
    return soup

def _extract_template(source):
    soup=_safe_template(source)
    blocks=soup.find_all('section')
    if not blocks:blocks=soup.find_all('main')
    if not blocks:blocks=[soup.body or soup]
    sections=[];fields=[]
    for i,section in enumerate(blocks):
        sid='section_'+str(i+1)
        section['data-ac-section']=sid
        heading=section.find(['h1','h2','h3','h4','h5','h6'])
        sections.append({'id':sid,'name':heading.get_text(' ',strip=True)[:70] if heading else 'Section '+str(i+1),'order':i+1})
        nodes=section.find_all(['h1','h2','h3','h4','h5','h6','p','a','img'])
        for j,node in enumerate(nodes):
            if len(fields)>=240:break
            kind='image' if node.name=='img' else 'link' if node.name=='a' else 'text'
            attr='src' if kind=='image' else 'href' if kind=='link' else 'text'
            value=str(node.get(attr,'')) if attr!='text' else node.get_text(' ',strip=True)
            if not value:continue
            key=f'{sid}_field_{j+1}'
            node['data-ac-field']=key
            fields.append({'key':key,'section_id':sid,'label':('Image' if kind=='image' else 'Link' if kind=='link' else node.name.upper())+' '+str(j+1),'kind':kind,'tag':node.name,'attr':attr,'default':value[:4000],'mode':'page'})
    return str(soup),sections,fields

def _template_revision(t):
    return hashlib.sha256(json.dumps([t.source_html,t.sections,t.fields,t.approved],sort_keys=True,ensure_ascii=False).encode()).hexdigest()

# Keep historical rows for dependent pages and rollback; no schema change.
TEMPLATE_RESET_AT=datetime(2026,11,29,13,19,24,tzinfo=timezone.utc) if APP_ENVIRONMENT=='production' else None
def _template_retired(t):
    if TEMPLATE_RESET_AT is None or t.updated_at is None:return False
    stamp=t.updated_at
    if stamp.tzinfo is None:stamp=stamp.replace(tzinfo=timezone.utc)
    return stamp<=TEMPLATE_RESET_AT

def _template_info(t):
    return {'id':t.id,'name':t.name,'approved':t.approved,'retired':_template_retired(t),'sections':t.sections,'fields':t.fields,'revision':_template_revision(t)}

def _editorial_info(p):
    return {'id':p.id,'kind':'editorial','page_module':p.page_module,'template_id':p.template_id,'title':p.title,'slug':p.slug,'values':p.values,'seo_title':p.seo_title,'meta_description':p.meta_description,'noindex':p.noindex,'published':p.published,'archived':p.archived,'edit_version':p.edit_version,'published_version':p.published_version,'has_unpublished_changes':bool(p.published and p.published_version!=p.edit_version)}

def _render_editorial(t,p,preview=False):
    soup=BeautifulSoup(t.source_html,'html.parser')
    for field in t.fields:
        if field.get('mode')!='page':continue
        node=soup.find(attrs={'data-ac-field':field['key']})
        if not node:continue
        value=str((p.values or {}).get(field['key'],field['default']))[:4000]
        if field['kind']=='text':node.clear();node.append(value)
        elif field['kind']=='image' and re.fullmatch(r'https://[^\s]+',value):node['src']=value
        elif field['kind']=='link' and (value.startswith('/') and not value.startswith('//') or re.fullmatch(r'https://[^\s]+',value)):node['href']=value
    # Editorial templates cannot execute JavaScript, even on their own published URLs.
    body=str(soup.body or soup)
    head=f'<meta name="robots" content="{"noindex,nofollow" if preview or p.noindex else "index,follow"}">' \
         +f'<title>{escape(p.seo_title or p.title)}</title><meta name="description" content="{escape(p.meta_description,quote=True)}">'
    canonical=PUBLIC_SITE_URL+'/site/'+quote(p.slug)
    return '<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+head+f'<link rel="canonical" href="{escape(canonical,quote=True)}">' \
           +'<style>body{font:15px/1.6 system-ui, sans-serif;max-width:1160px;margin:auto;padding:35px;color:#161616}img{max-width:100%;height:auto}section{margin-bottom:36px}h1,h2,h3{line-height:1.16}a{color:#d7191d}</style></head><body>'+body+'</body></html>'

@app.get('/api/admin/templates')
def get_templates(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [_template_info(t) for t in db.scalars(select(ContentTemplate).order_by(ContentTemplate.id.desc())).all()]

@app.post('/api/admin/projects/inspect')
async def inspect_uploaded_project(file:UploadFile=File(...),user:User=Depends(require_manager)):
    """Inspect a JSX/TSX/Vue/Astro source file or ZIP without running build code."""
    raw=await file.read(24*1024*1024+1)
    if len(raw)>24*1024*1024:raise HTTPException(413,'Project must be 24 MB or smaller')
    try:return inspect_project(file.filename or 'project.zip',raw)
    except ValueError as error:raise HTTPException(422,str(error)) from error

@app.post('/api/admin/templates/import-project',status_code=201)
async def import_static_project_template(
    file:UploadFile=File(...),source_path:str=Form(...),name:str=Form(''),
    user:User=Depends(require_manager),db:Session=Depends(get_db)
):
    """Only import meaningful static HTML from an archive; never execute source projects."""
    if not (file.filename or '').lower().endswith('.zip'):
        raise HTTPException(422,'Choose a ZIP project containing a built HTML page')
    raw=await file.read(24*1024*1024+1)
    if len(raw)>24*1024*1024:raise HTTPException(413,'Project must be 24 MB or smaller')
    try:source=extract_html_from_zip(raw,source_path)
    except ValueError as error:raise HTTPException(422,str(error)) from error
    clean,sections,fields=_extract_template(source)
    if not fields:raise HTTPException(422,'No editable content detected in the selected HTML page')
    label=name.strip() or source_path.rsplit('/',1)[-1].rsplit('.',1)[0]
    t=ContentTemplate(name=label[:160],source_html=clean,sections=sections,fields=fields)
    db.add(t);db.flush();log(db,user,'template.import.project',str(t.id));db.commit()
    return _template_info(t)

@app.post('/api/admin/templates',status_code=201)
async def upload_template(file:UploadFile=File(...),name:str=Form(''),user:User=Depends(require_manager),db:Session=Depends(get_db)):
    if not (file.filename or '').lower().endswith('.html'):raise HTTPException(422,'Upload an .html file')
    raw=await file.read(1500001)
    if len(raw)>1500000:raise HTTPException(413,'HTML must be under 1.5 MB')
    try:source=raw.decode('utf-8')
    except UnicodeDecodeError:raise HTTPException(422,'Use UTF-8 encoded HTML')
    clean,sections,fields=_extract_template(source)
    if not fields:raise HTTPException(422,'No editable text or image fields detected')
    t=ContentTemplate(name=(name.strip() or (file.filename or 'Template')[:-5])[:160],source_html=clean,sections=sections,fields=fields)
    db.add(t);db.flush();log(db,user,'template.upload',str(t.id));db.commit();return _template_info(t)

class TemplateMappingInput(BaseModel):
    fields: list[dict]
    approved: bool = False
@app.patch('/api/admin/templates/{id}')
def update_template(id:int,data:TemplateMappingInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    t=db.get(ContentTemplate,id)
    if not t:raise HTTPException(404,'Template not found')
    if _template_retired(t):raise HTTPException(409,'This template was retired during the Listing Page 2 reset')
    expected={f['key']:f for f in t.fields}
    if {f.get('key') for f in data.fields}!=set(expected):raise HTTPException(422,'The original field mapping must be preserved')
    updated=[]
    for f in data.fields:
        prev=expected[f['key']]
        mode=f.get('mode')
        if mode not in ('static','page'):raise HTTPException(422,'Field mode must be static or page')
        updated.append({**prev,'mode':mode,'label':str(f.get('label') or prev['label'])[:100]})
    if (updated!=t.fields or data.approved!=t.approved) and db.scalar(select(EditorialPage.id).where(EditorialPage.template_id==id).limit(1)):
        raise HTTPException(409,'Template is in use. Duplicate it before changing field permissions.')
    t.fields=updated;t.approved=data.approved;t.updated_at=datetime.now(timezone.utc)
    log(db,user,'template.mapping',str(t.id));db.commit();return _template_info(t)


class TemplateSectionInput(BaseModel):
    operation: Literal['reorder','delete','duplicate','import']
    revision: str
    section_id: str = ''
    source_template_id: int | None = None
    ordered_section_ids: list[str] = Field(default_factory=list,max_length=120)

def _section_nodes(soup,sections):
    ids=[s['id'] for s in sections]
    nodes=[soup.find(attrs={'data-ac-section':sid}) for sid in ids]
    if not nodes or any(n is None or n.name!='section' for n in nodes) or any(n.parent is not nodes[0].parent for n in nodes):
        raise HTTPException(422,'Structural editing requires sibling HTML section elements. Import a flat section layout first.')
    if len(set(ids))!=len(ids):
        raise HTTPException(422,'Duplicate section identifiers')
    return dict(zip(ids,nodes))

def _edit_template_structure(target,operation,section_id='',ordered_ids=None,source=None):
    soup=BeautifulSoup(target.source_html,'html.parser')
    sections=[dict(s) for s in target.sections]
    fields=[dict(f) for f in target.fields]
    nodes=_section_nodes(soup,sections)
    ids=list(nodes)
    if operation=='reorder':
        order=ordered_ids or []
        if len(order)!=len(ids) or set(order)!=set(ids):
            raise HTTPException(422,'Every section must appear exactly once')
        # Keep unrelated siblings in their original slots.
        placeholders=[]
        for sid in ids:
            marker=soup.new_tag('span')
            nodes[sid].replace_with(marker)
            placeholders.append(marker)
        for marker,sid in zip(placeholders,order):marker.replace_with(nodes[sid])
        by_id={s['id']:s for s in sections}
        sections=[by_id[sid] for sid in order]
    elif operation=='delete':
        if section_id not in nodes:raise HTTPException(404,'Section not found')
        if len(ids)<=1:raise HTTPException(422,'Keep at least one section')
        nodes[section_id].decompose()
        sections=[s for s in sections if s['id']!=section_id]
        fields=[f for f in fields if f['section_id']!=section_id]
    else:
        origin=source if operation=='import' else target
        if origin is None:raise HTTPException(422,'Choose a source template')
        source_soup=BeautifulSoup(origin.source_html,'html.parser')
        origin_nodes=_section_nodes(source_soup,origin.sections)
        if section_id not in origin_nodes:raise HTTPException(404,'Source section not found')
        if len(sections)>=120:raise HTTPException(422,'Maximum 120 sections')
        source_fields=[f for f in origin.fields if f['section_id']==section_id]
        if len(fields)+len(source_fields)>240:raise HTTPException(422,'Maximum 240 fields')
        new_id='section_'+uuid.uuid4().hex[:16]
        copied=origin_nodes[section_id].extract()
        copied['data-ac-section']=new_id
        keys={f['key']:new_id+'_field_'+str(i+1) for i,f in enumerate(source_fields)}
        for node in [copied,*copied.find_all(True)]:
            node.attrs.pop('id',None)
            if node.has_attr('data-ac-field'):
                old=node['data-ac-field']
                if old in keys:node['data-ac-field']=keys[old]
                else:node.attrs.pop('data-ac-field',None)
        for f in source_fields:fields.append({**f,'key':keys[f['key']],'section_id':new_id,'mode':'static'})
        original=next(s for s in origin.sections if s['id']==section_id)
        new_section={'id':new_id,'name':(original['name']+(' (copy)' if operation=='duplicate' else ''))[:70],'order':0}
        if operation=='duplicate':
            nodes[section_id].insert_after(copied)
            sections.insert(ids.index(section_id)+1,new_section)
        else:
            nodes[ids[-1]].insert_after(copied)
            sections.append(new_section)
    for i,s in enumerate(sections):s['order']=i+1
    order={s['id']:s['order'] for s in sections}
    fields.sort(key=lambda f:order[f['section_id']])
    return str(soup),sections,fields

@app.post('/api/admin/templates/{id}/fork',status_code=201)
def fork_template(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    t=db.get(ContentTemplate,id)
    if not t:raise HTTPException(404,'Template not found')
    if _template_retired(t):raise HTTPException(409,'This template was retired during the Listing Page 2 reset')
    copy=ContentTemplate(name=(t.name[:145]+' (copy)'),source_html=t.source_html,sections=t.sections,fields=t.fields,approved=False)
    db.add(copy);db.flush();log(db,user,'template.fork',str(copy.id));db.commit()
    return _template_info(copy)

@app.post('/api/admin/templates/{id}/sections')
def edit_template_sections(id:int,data:TemplateSectionInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    t=db.scalar(select(ContentTemplate).where(ContentTemplate.id==id).with_for_update())
    if not t:raise HTTPException(404,'Template not found')
    if _template_retired(t):raise HTTPException(409,'This template was retired during the Listing Page 2 reset')
    if data.revision!=_template_revision(t):raise HTTPException(409,'Template changed. Reload it before editing.')
    if db.scalar(select(EditorialPage.id).where(EditorialPage.template_id==id).limit(1)):
        raise HTTPException(409,'Template is in use. Duplicate the template before changing its structure.')
    source=db.get(ContentTemplate,data.source_template_id) if data.source_template_id is not None else None
    if source and _template_retired(source):raise HTTPException(409,'Source template was retired')
    t.source_html,t.sections,t.fields=_edit_template_structure(t,data.operation,data.section_id,data.ordered_section_ids,source)
    t.approved=False
    t.updated_at=datetime.now(timezone.utc)
    log(db,user,'template.section.'+data.operation,str(id));db.commit()
    return _template_info(t)

@app.get('/api/admin/templates/{id}/preview',response_class=HTMLResponse)
def preview_template(id:int,_:User=Depends(require_admin),db:Session=Depends(get_db)):
    t=db.get(ContentTemplate,id)
    if not t:raise HTTPException(404,'Template not found')
    fake=type('Sample',(),{'title':t.name,'seo_title':t.name,'meta_description':'Preview only','slug':'preview','values':{},'noindex':True})()
    return HTMLResponse(_render_editorial(t,fake,preview=True),headers={'Content-Security-Policy':"default-src 'none'; img-src https: data:; style-src 'unsafe-inline'; sandbox"})

class EditorialInput(BaseModel):
    template_id:int
    page_module:Literal['category','solution']='category'
    title:str=Field(min_length=3,max_length=220)
    slug:str=''
    values:dict[str,str]=Field(default_factory=dict)
    seo_title:str=''
    meta_description:str=''
    noindex:bool=False
    edit_version:int|None=None

@app.get('/api/admin/pages')
def get_editorial_pages(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [_editorial_info(p) for p in db.scalars(select(EditorialPage).order_by(EditorialPage.id.desc())).all()]

@app.post('/api/admin/pages',status_code=201)
def create_editorial_page(data:EditorialInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    t=db.get(ContentTemplate,data.template_id)
    if not t or not t.approved or _template_retired(t):raise HTTPException(422,'Choose an approved template')
    slug=slugify(data.slug or data.title)
    if not slug or db.scalar(select(EditorialPage).where(EditorialPage.slug==slug)):raise HTTPException(409,'Page slug in use')
    allowed={f['key'] for f in t.fields if f['mode']=='page'}
    if any(k not in allowed or not isinstance(v,str) for k,v in data.values.items()):raise HTTPException(422,'Values contain fields that are not editable')
    p=EditorialPage(template_id=t.id,page_module=data.page_module,title=data.title,slug=slug,values=data.values,seo_title=data.seo_title,meta_description=data.meta_description,noindex=data.noindex)
    db.add(p);db.flush();log(db,user,'editorial.create',str(p.id));db.commit();return _editorial_info(p)

@app.patch('/api/admin/pages/{id}')
def update_editorial_page(id:int,data:EditorialInput,user:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.scalar(select(EditorialPage).where(EditorialPage.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    if p.archived:raise HTTPException(409,'Restore the page before editing')
    if p.published and user.role!='admin':raise HTTPException(403,'Only admins can change published pages')
    if data.edit_version is None:raise HTTPException(428,'edit_version required')
    if data.edit_version!=p.edit_version:raise HTTPException(409,'Page changed by another editor')
    if data.template_id!=p.template_id:raise HTTPException(422,'Template cannot change after page creation')
    if 'page_module' in data.model_fields_set and data.page_module!=p.page_module:raise HTTPException(422,'Page module cannot change after creation')
    t=db.get(ContentTemplate,p.template_id)
    allowed={f['key'] for f in t.fields if f['mode']=='page'}
    if any(k not in allowed or not isinstance(v,str) for k,v in data.values.items()):raise HTTPException(422,'Only approved variable fields may be edited')
    slug=slugify(data.slug or data.title)
    if not slug:raise HTTPException(422,'Invalid slug')
    if p.published and slug!=p.slug:raise HTTPException(409,'Published page URLs cannot be changed while live')
    if db.scalar(select(EditorialPage).where(EditorialPage.slug==slug,EditorialPage.id!=id)):raise HTTPException(409,'Slug already used')
    for k in ('title','values','seo_title','meta_description','noindex'):setattr(p,k,getattr(data,k))
    p.slug=slug;p.edit_version+=1
    log(db,user,'editorial.update',str(id));db.commit();return _editorial_info(p)

@app.post('/api/admin/pages/{id}/publish')
def publish_editorial(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(EditorialPage).where(EditorialPage.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    if p.archived:raise HTTPException(409,'Restore the page before publishing')
    t=db.get(ContentTemplate,p.template_id)
    if not t or not t.approved or not p.seo_title.strip() or len(p.meta_description.strip())<40:
        raise HTTPException(422,'Approve template and complete SEO title and 40+ character meta description')
    p.published=True;p.edit_version+=1
    p.published_html=_render_editorial(t,p)
    p.published_version=p.edit_version
    p.published_noindex=p.noindex
    log(db,user,'editorial.publish',str(id));db.commit();return _editorial_info(p)


@app.post('/api/admin/pages/{id}/archive')
def archive_editorial(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(EditorialPage).where(EditorialPage.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    p.archived=True;p.published=False;p.edit_version+=1
    log(db,user,'editorial.archive',str(id));db.commit();return _editorial_info(p)

@app.post('/api/admin/pages/{id}/restore')
def restore_editorial(id:int,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    p=db.scalar(select(EditorialPage).where(EditorialPage.id==id).with_for_update())
    if not p:raise HTTPException(404,'Page not found')
    if not p.archived:raise HTTPException(409,'Page is not archived')
    p.archived=False;p.published=False;p.edit_version+=1
    log(db,user,'editorial.restore',str(id));db.commit();return _editorial_info(p)

@app.delete('/api/admin/pages/{id}')
def delete_editorial(id:int,edit_version:int=Query(...,ge=1),user:User=Depends(require_manager),db:Session=Depends(get_db)):
    page=db.scalar(select(EditorialPage).where(EditorialPage.id==id).with_for_update())
    if not page:raise HTTPException(404,'Page not found')
    if page.edit_version!=edit_version:raise HTTPException(409,'Page changed. Refresh before deleting.')
    if page.published:raise HTTPException(409,'Archive the published page before permanently deleting it.')
    log(db,user,'editorial.delete',str(id))
    db.delete(page)
    try:db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,'This page has linked records. Keep it archived instead.')
    return {'deleted':True,'id':id}

@app.get('/api/admin/pages/{id}/preview',response_class=HTMLResponse)
def preview_editorial(id:int,_:User=Depends(require_admin),db:Session=Depends(get_db)):
    p=db.get(EditorialPage,id)
    if not p:raise HTTPException(404,'Page not found')
    t=db.get(ContentTemplate,p.template_id)
    return HTMLResponse(_render_editorial(t,p,preview=True),headers={'Content-Security-Policy':"default-src 'none'; img-src https: data:; style-src 'unsafe-inline'; sandbox"})

@app.get('/site/{slug}',response_class=HTMLResponse)
def public_editorial(slug:str,db:Session=Depends(get_db)):
    p=db.scalar(select(EditorialPage).where(EditorialPage.slug==slug,EditorialPage.published.is_(True),EditorialPage.archived.is_(False)))
    if not p:return _redirect_or_404(db,'/site/'+slug)
    t=db.get(ContentTemplate,p.template_id)
    return HTMLResponse(p.published_html or _render_editorial(t,p),headers={'Content-Security-Policy':"default-src 'none'; img-src https: data:; style-src 'unsafe-inline'; sandbox",'Cache-Control':'no-cache','X-Robots-Tag':'noindex, nofollow' if (p.published_noindex if p.published_noindex is not None else p.noindex) else 'index, follow'})


def _s3():
    if not S3_ENDPOINT_URL or not S3_ACCESS_KEY or not S3_SECRET_KEY:
        raise HTTPException(503,'Media storage is not configured')
    return boto3.client('s3',endpoint_url=S3_ENDPOINT_URL,aws_access_key_id=S3_ACCESS_KEY,
                        aws_secret_access_key=S3_SECRET_KEY,region_name='us-east-1')

@app.post('/api/admin/media',status_code=201)
async def upload_media(file:UploadFile=File(...),alt:str=Form(''),user:User=Depends(require_admin),db:Session=Depends(get_db)):
    raw=await file.read(8*1024*1024+1)
    if not raw or len(raw)>8*1024*1024:raise HTTPException(413,'Images must be below 8MB')
    try:
        Image.MAX_IMAGE_PIXELS=20_000_000
        with Image.open(io.BytesIO(raw)) as img:
            img.verify()
        with Image.open(io.BytesIO(raw)) as img:
            if img.format not in ('JPEG','PNG','WEBP'):
                raise HTTPException(422,'Use JPEG, PNG or WebP images')
            if img.width>5000 or img.height>5000:
                raise HTTPException(422,'Image dimensions must be at most 5000px')
            if img.width>2000 or img.height>2000:img.thumbnail((2000,2000))
            if img.mode not in ('RGB','L'):img=img.convert('RGB')
            output=io.BytesIO();img.save(output,format='JPEG',quality=83,optimize=True)
            payload=output.getvalue()
    except HTTPException:raise
    except (OSError,ValueError,UnidentifiedImageError,Image.DecompressionBombError):
        raise HTTPException(422,'Could not validate the image file')
    key='photos/'+uuid.uuid4().hex+'.jpg'
    try:
        storage=_s3()
        try:storage.head_bucket(Bucket=S3_BUCKET)
        except Exception:storage.create_bucket(Bucket=S3_BUCKET)
        storage.put_object(Bucket=S3_BUCKET,Key=key,Body=payload,ContentType='image/jpeg')
    except HTTPException:raise
    except Exception:raise HTTPException(503,'Photo storage is temporarily unavailable')
    asset=MediaAsset(object_key=key,filename=(file.filename or 'photo')[:220],mime_type='image/jpeg',alt=alt[:240],bytes=len(payload),uploaded_by=user.id)
    db.add(asset);db.flush();log(db,user,'media.upload',str(asset.id));db.commit()
    return {'id':asset.id,'url':'/api/media/'+str(asset.id),'alt':asset.alt,'bytes':asset.bytes}

@app.get('/api/admin/media')
def list_media(_:User=Depends(require_admin),db:Session=Depends(get_db)):
    return [{'id':a.id,'url':'/api/media/'+str(a.id),'alt':a.alt,'filename':a.filename,'bytes':a.bytes} for a in db.scalars(select(MediaAsset).order_by(MediaAsset.id.desc()).limit(200)).all()]

class MediaMetadataInput(BaseModel):
    filename:str=Field(min_length=1,max_length=220)
    alt:str=Field(default='',max_length=240)

@app.patch('/api/admin/media/{id}')
def update_media_metadata(id:int,data:MediaMetadataInput,user:User=Depends(require_manager),db:Session=Depends(get_db)):
    asset=db.get(MediaAsset,id)
    if not asset:raise HTTPException(404,'Asset not found')
    if not data.filename.strip():raise HTTPException(422,'Filename required')
    asset.filename=data.filename.strip();asset.alt=data.alt.strip()
    log(db,user,'media.metadata.update',str(id));db.commit()
    return {'id':asset.id,'url':'/api/media/'+str(asset.id),'alt':asset.alt,'filename':asset.filename,'bytes':asset.bytes}

def _asset_reference(value,id):
    if isinstance(value,dict):return any(_asset_reference(v,id) for v in value.values())
    if isinstance(value,list):return any(_asset_reference(v,id) for v in value)
    if not isinstance(value,str):return False
    path='/api/media/'+str(id)
    if value==path:return True
    if value.startswith(PUBLIC_SITE_URL+path) and value[len(PUBLIC_SITE_URL+path):] in ('',):return True
    return False

def _html_asset_reference(html,id):
    if not html:return False
    soup=BeautifulSoup(html,'html.parser')
    return any(_asset_reference(str(el.get('src','')),id) or _asset_reference(str(el.get('href','')),id)
               for el in soup.select('[src],[href]'))

@app.get('/api/admin/media/{id}/usage')
def media_usage(id:int,_:User=Depends(require_admin),db:Session=Depends(get_db)):
    if not db.get(MediaAsset,id):raise HTTPException(404,'Asset not found')
    usage=[]
    for p in db.scalars(select(Property)).all():
        draft=capture_property_snapshot(p)
        draft['rooms']=[room_json(r) for r in p.rooms]
        if _asset_reference(draft,id) or _asset_reference(p.custom_layers,id):
            usage.append({'kind':'property','id':p.id,'name':p.name,'version':'draft'})
        if p.published and not p.archived and _asset_reference(p.published_snapshot or {},id):
            usage.append({'kind':'property','id':p.id,'name':p.name,'version':'published'})
    for p in db.scalars(select(EditorialPage)).all():
        if _asset_reference(p.values,id):usage.append({'kind':'editorial','id':p.id,'name':p.title,'version':'draft'})
        if p.published and not p.archived and _html_asset_reference(p.published_html,id):
            usage.append({'kind':'editorial','id':p.id,'name':p.title,'version':'published'})
    for t in db.scalars(select(ContentTemplate)).all():
        if _asset_reference(t.fields,id) or _html_asset_reference(t.source_html,id):
            usage.append({'kind':'template','id':t.id,'name':t.name,'version':'template'})
    return usage

@app.get('/api/media/{id}')
def media_asset(id:int,db:Session=Depends(get_db)):
    a=db.get(MediaAsset,id)
    if not a:raise HTTPException(404,'Image not found')
    try:
        obj=_s3().get_object(Bucket=S3_BUCKET,Key=a.object_key)
        content=obj['Body'].read(8*1024*1024)
    except HTTPException:raise
    except Exception:raise HTTPException(503,'Image storage unavailable')
    return Response(content,media_type=a.mime_type,headers={'Cache-Control':'public, max-age=86400','X-Content-Type-Options':'nosniff'})
