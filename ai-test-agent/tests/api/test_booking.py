import pytest
import requests

BASE = "https://restful-booker.herokuapp.com"
BODY = {"firstname": "Malar", "lastname": "QA", "totalprice": 500, "depositpaid": True,
        "bookingdates": {"checkin": "2027-01-01", "checkout": "2027-01-05"}}


@pytest.fixture(scope="module")
def token():
    r = requests.post(f"{BASE}/auth", json={"username": "admin", "password": "password123"}, timeout=15)
    assert r.status_code == 200
    return r.json()["token"]


@pytest.fixture
def booking_id():
    r = requests.post(f"{BASE}/booking", json=BODY, timeout=15)
    assert r.status_code == 200
    return r.json()["bookingid"]


def test_create_and_get_booking(booking_id):
    g = requests.get(f"{BASE}/booking/{booking_id}", timeout=15)
    assert g.status_code == 200
    assert g.json()["firstname"] == "Malar"


def test_auth_bad_credentials_has_no_token():
    r = requests.post(f"{BASE}/auth", json={"username": "admin", "password": "wrong"}, timeout=15)
    assert "token" not in r.json()


def test_update_booking(booking_id, token):
    new = {**BODY, "totalprice": 999}
    r = requests.put(f"{BASE}/booking/{booking_id}", json=new,
                     cookies={"token": token}, timeout=15)
    assert r.status_code == 200
    assert r.json()["totalprice"] == 999


def test_update_without_token_is_forbidden(booking_id):
    r = requests.put(f"{BASE}/booking/{booking_id}", json=BODY, timeout=15)
    assert r.status_code == 403


def test_delete_booking(booking_id, token):
    r = requests.delete(f"{BASE}/booking/{booking_id}", cookies={"token": token}, timeout=15)
    assert r.status_code == 201
    assert requests.get(f"{BASE}/booking/{booking_id}", timeout=15).status_code == 404


def test_get_missing_booking_returns_404():
    assert requests.get(f"{BASE}/booking/999999999", timeout=15).status_code == 404
