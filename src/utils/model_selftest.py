"""Self-tests for the models, triggered from Postman with POST /dev/selftest.

Each test writes real rows through the models inside a savepoint that is ALWAYS rolled back, so the
live database is never changed. Every model batch adds its imports at the top and its tests at the bottom.
"""
import uuid

from ..extensions import db
from ..models.company import Company
from ..models.employee_verification import EmployeeVerification
from ..models.platform_setting import PlatformSetting
from ..models.user import User

SELFTESTS = []


def selftest(name):
    def register(fn):
        SELFTESTS.append((name, fn))
        return fn
    return register


class _Rollback(Exception):
    pass


def run_all():
    results = []
    try:
        for name, fn in SELFTESTS:
            try:
                with db.session.begin_nested():
                    fn(db.session)
                    db.session.flush()
                    raise _Rollback()
            except _Rollback:
                results.append({"test": name, "ok": True})
            except Exception as exc:
                results.append({"test": name, "ok": False, "error": f"{type(exc).__name__}: {exc}"})
    finally:
        db.session.rollback()
        db.session.remove()
    return results


# ---------------------------------------------------------------- factories (reused by later batches)
def uniq() -> str:
    return str(uuid.uuid4().int)[:9]


def make_company(s, **kw):
    c = Company(name=f"ZZ MODEL TEST Co {uniq()}", **kw)
    s.add(c)
    s.flush()
    return c


def make_user(s, company=None, **kw):
    u = User(company=company, full_name=kw.pop("full_name", "ZZ Test User"),
             phone=kw.pop("phone", f"+260{uniq()}"), password_hash="x", **kw)
    s.add(u)
    s.flush()
    return u


# ---------------------------------------------------------------- batch 1 tests
@selftest("company and user: defaults, relationship, password, to_dict")
def _company_user(s):
    c = make_company(s)
    assert c.agreement_status == "in_discussion" and not c.can_onboard_employees
    c.agreement_status = "signed"
    assert c.can_onboard_employees
    u = make_user(s, company=c, employee_id="E1")
    assert u.status == "invited" and u.is_platform_admin is False and not u.is_active
    assert u.company.id == c.id and c.users == [u]
    u.set_password("secret123")
    assert u.check_password("secret123") and not u.check_password("wrong")
    d = u.to_dict()
    assert "password_hash" not in d and d["company_id"] == str(c.id)
    u.status = "active"
    assert u.is_active and u.get_id() == str(u.id)


@selftest("user: payout account waiting period")
def _payout(s):
    u = make_user(s)
    assert not u.payout_account_usable(24)           # no account yet
    u.set_payout_account(" 0971234567 ")
    assert u.payout_account == "0971234567"
    assert not u.payout_account_usable(24)           # just changed: must wait
    assert u.payout_account_usable(0)


@selftest("employee verification: links a user to the admin who checked them")
def _verification(s):
    c = make_company(s)
    emp = make_user(s, company=c)
    admin = make_user(s, is_platform_admin=True)
    v = EmployeeVerification(user=emp, verifier=admin, checklist={"employee_id": True, "contract": True})
    s.add(v)
    s.flush()
    assert v.verified_at is not None and v.checklist["contract"] is True
    assert v.user.id == emp.id and v.verifier.id == admin.id
    assert emp.verifications == [v]


@selftest("platform setting: get, set, typed values")
def _settings(s):
    admin = make_user(s, is_platform_admin=True)
    key = f"zz_test_{uniq()}"
    assert PlatformSetting.get(key, "missing") == "missing"
    PlatformSetting.set(key, 72, updated_by=admin.id)
    s.flush()
    assert PlatformSetting.get_int(key) == 72
    PlatformSetting.set(key, "0.05", updated_by=admin.id)
    s.flush()
    assert str(PlatformSetting.get_decimal(key)) == "0.05"
    assert PlatformSetting.get_int("approval_expiry_hours") == 72      # the row created by the schema script