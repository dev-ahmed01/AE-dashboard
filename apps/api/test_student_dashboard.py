"""Student dashboard ownership and validation regressions."""
from datetime import date
from decimal import Decimal
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


@pytest.fixture
def accounts():
    # Import only after test collection: existing flow tests set testing configuration before importing app.
    from app import Base, User, StudentProfile, StudentTenancy, StudentInternship
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine,tables=[User.__table__,StudentProfile.__table__,StudentTenancy.__table__,StudentInternship.__table__])
    with Session(engine) as db:
        first=User(name='Student One',email='first@example.test',role='student',password_hash='unused')
        second=User(name='Student Two',email='second@example.test',role='student',password_hash='unused')
        staff=User(name='Staff',email='staff@example.test',role='admin',password_hash='unused')
        db.add_all([first,second,staff]);db.commit()
        yield db,first,second,staff
    engine.dispose()

def test_student_gate(accounts):
    from app import require_student
    _,student,_,staff=accounts
    assert require_student(student) is student
    with pytest.raises(HTTPException) as error:require_student(staff)
    assert error.value.status_code==403

def test_profile_private_and_persistent(accounts):
    from app import StudentProfileInput, get_student_profile, save_student_profile
    db,first,second,_=accounts
    assert get_student_profile(first,db)['course']==''
    saved=save_student_profile(StudentProfileInput(name='Student Updated',course='Computer Science',university='Example University'),first,db)
    assert saved['email']==first.email
    assert get_student_profile(first,db)['course']=='Computer Science'
    assert get_student_profile(second,db)['course']==''

def test_tenancy_is_private_and_date_order_validated(accounts):
    from app import StudentTenancyInput, submit_student_tenancy, student_tenancies
    db,first,second,_=accounts
    data=StudentTenancyInput(property_name='Example Residence',city='Kingston',room_type='Ensuite',weekly_rent=Decimal('185.00'),move_in=date(2027,1,15),tenancy_end=date(2027,7,30),address='Example Street')
    row=submit_student_tenancy(data,first,db)
    assert row['status']=='submitted'
    assert len(student_tenancies(first,db))==1
    assert student_tenancies(second,db)==[]
    with pytest.raises(HTTPException) as error:submit_student_tenancy(data.model_copy(update={'tenancy_end':date(2027,1,1)}),first,db)
    assert error.value.status_code==422

def test_internship_registration_is_private_and_idempotent(accounts):
    from app import StudentInternshipInput, register_internship_interest, student_internships
    db,first,second,_=accounts
    data=StudentInternshipInput(programme='ambassador')
    row=register_internship_interest(data,first,db)
    assert row['status']=='submitted'
    assert register_internship_interest(data,first,db)['id']==row['id']
    assert len(student_internships(first,db))==1
    assert student_internships(second,db)==[]


def test_signup_without_email_service_cannot_claim_existing_guest_records(monkeypatch):
    from datetime import datetime,timezone
    from starlette.requests import Request
    import app as service
    monkeypatch.setattr(service,'APP_ENVIRONMENT','production')
    monkeypatch.setattr(service,'SMTP_HOST','')
    monkeypatch.setattr(service,'SMTP_FROM','')
    monkeypatch.setattr(service,'JWT_SECRET','isolated-signup-test-secret-at-least-32-chars')
    monkeypatch.delenv('DEV_AUTO_VERIFY_EMAIL',raising=False)
    engine=create_engine('sqlite://')
    service.Base.metadata.create_all(engine,tables=[service.User.__table__,service.Property.__table__,service.Room.__table__,service.Enquiry.__table__,service.RateEvent.__table__])
    req=Request({'type':'http','method':'POST','path':'/api/auth/register','headers':[],'client':('127.0.0.1',12345)})
    with Session(engine) as db:
        property=service.Property(name='Existing Residence',slug='existing-residence',city='Kingston')
        db.add(property);db.flush()
        guest=service.Enquiry(property_id=property.id,name='Existing guest',email='signup@example.com',consent_at=datetime.now(timezone.utc))
        db.add(guest);db.commit()
        details=service.Registration(name='New Student',email='signup@example.com',password='strong-isolated-test-password')
        result=service.register(details,req,db)
        assert result['token']
        assert result['user']['role']=='student'
        assert result['user']['email_verified'] is False
        assert result['verification_required'] is False
        assert db.get(service.Enquiry,guest.id).student_id is None
        login=service.login(service.Credentials(identifier='signup@example.com',password=details.password),req,db)
        assert login['user']['id']==result['user']['id']
        assert db.get(service.Enquiry,guest.id).student_id is None
        with pytest.raises(HTTPException) as error:service.register(details,req,db)
        assert error.value.status_code==409
    engine.dispose()
