from app import create_app
from app.extensions import db
from app.models import User
from config import TestConfig


def register(client, **overrides):
    data = {
        "email": "user@example.com",
        "display_name": "Example User",
        "username": "example.user",
        "password": "StrongPass1",
    }
    data.update(overrides)
    return client.post("/auth/register", data=data, follow_redirects=False)


def test_successful_registration(client, app):
    response = register(client)
    assert response.status_code == 302
    with app.app_context():
        user = db.session.execute(db.select(User).where(User.username == "example.user")).scalar_one()
        assert user.email == "user@example.com"
        assert user.check_password("StrongPass1")
        assert not user.check_password("wrong")


def test_duplicate_username(client):
    assert register(client).status_code == 302
    client.post("/auth/logout")
    response = register(client, email="other@example.com", username="EXAMPLE.USER")
    assert b"That username is already in use" in response.data


def test_duplicate_email(client):
    assert register(client).status_code == 302
    client.post("/auth/logout")
    response = register(client, email="USER@example.com", username="other.user")
    assert b"That email is already in use" in response.data


def test_invalid_email(client):
    response = register(client, email="not-an-email")
    assert b"Invalid email address" in response.data


def test_weak_password(client):
    response = register(client, password="weak")
    assert b"Field must be between 8 and 128 characters" in response.data


def test_password_missing_character_types(client):
    response = register(client, password="alllower1")
    assert b"Password must contain uppercase, lowercase, and numeric characters" in response.data


def test_login_with_username(app, client):
    with app.app_context():
        user = User(username="login.user", email="login@example.com", display_name="Login User")
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()
    response = client.post("/auth/login", data={"identifier": "LOGIN.USER", "password": "StrongPass1"}, follow_redirects=False)
    assert response.status_code == 302
    assert client.get("/").status_code == 200


def test_login_with_email(app, client):
    with app.app_context():
        user = User(username="email.user", email="email@example.com", display_name="Email User")
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()
    response = client.post("/auth/login", data={"identifier": "EMAIL@example.com", "password": "StrongPass1"}, follow_redirects=False)
    assert response.status_code == 302
    assert client.get("/").status_code == 200


def test_login_honors_safe_next_redirect(app, client):
    with app.app_context():
        user = User(username="redirect.user", email="redirect@example.com", display_name="Redirect User")
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()

    response = client.post(
        "/auth/login?next=/settings",
        data={"identifier": "redirect.user", "password": "StrongPass1"},
        follow_redirects=False,
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/settings")
    assert client.get(response.headers["Location"]).status_code == 200


def test_login_rejects_external_next_redirect(app, client):
    with app.app_context():
        user = User(username="external.next", email="external.next@example.com", display_name="External Next")
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()

    response = client.post(
        "/auth/login?next=https://example.com/phishing",
        data={"identifier": "external.next", "password": "StrongPass1"},
        follow_redirects=False,
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_login_rejects_backslash_next_redirect(app, client):
    with app.app_context():
        user = User(username="backslash.next", email="backslash.next@example.com", display_name="Backslash Next")
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()

    response = client.post(
        "/auth/login?next=\\\\evil.example",
        data={"identifier": "backslash.next", "password": "StrongPass1"},
        follow_redirects=False,
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_incorrect_password(app, client):
    with app.app_context():
        user = User(username="wrong.user", email="wrong@example.com", display_name="Wrong User")
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()
    response = client.post("/auth/login", data={"identifier": "wrong.user", "password": "WrongPass1"}, follow_redirects=True)
    assert b"The username or password is incorrect" in response.data


def test_logout(app, client):
    with app.app_context():
        user = User(username="logout.user", email="logout@example.com", display_name="Logout User")
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()
    assert client.post("/auth/login", data={"identifier": "logout.user", "password": "StrongPass1"}).status_code == 302
    response = client.post("/auth/logout", follow_redirects=False)
    assert response.status_code == 302
    assert "/auth/login" in client.get("/", follow_redirects=False).headers["Location"]


def test_unauthenticated_and_authenticated_access(client, app):
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]
    with app.app_context():
        user = User(username="route.user", email="route@example.com", display_name="Route User")
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()
    client.post("/auth/login", data={"identifier": "route.user", "password": "StrongPass1"})
    assert client.get("/").status_code == 200


def test_csrf_protection(client):
    class CSRFTestConfig(TestConfig):
        WTF_CSRF_ENABLED = True

    csrf_app = create_app(CSRFTestConfig)
    with csrf_app.app_context():
        db.create_all()
    csrf_client = csrf_app.test_client()
    response = csrf_client.post("/auth/register", data={
        "email": "csrf@example.com",
        "display_name": "CSRF User",
        "username": "csrf.user",
        "password": "StrongPass1",
    })
    assert response.status_code == 400
