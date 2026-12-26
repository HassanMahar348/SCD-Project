from app.extensions import db
from app.models import Post, User


def test_login_page_renders(client):
    response = client.get("/auth/login")
    assert response.status_code == 200
    assert b"Instagram" in response.data


def test_login_page_renders_with_malformed_session_user_id(client):
    with client.session_transaction() as session:
        session["_user_id"] = "not-an-integer"
        session["_fresh"] = True

    response = client.get("/auth/login")

    assert response.status_code == 200
    assert b"Instagram" in response.data


def test_login_page_renders_with_oversized_session_user_id(client):
    with client.session_transaction() as session:
        session["_user_id"] = "999999999999999999999999999999999999"
        session["_fresh"] = True

    response = client.get("/auth/login")

    assert response.status_code == 200
    assert b"Instagram" in response.data


def test_register_page_renders(client):
    response = client.get("/auth/register")
    assert response.status_code == 200
    assert b"Sign up" in response.data


def test_protected_route_redirects_to_login(client):
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_registration_and_login(app, client):
    response = client.post("/auth/register", data={
        "email": "person@example.com",
        "display_name": "Test Person",
        "username": "test.person",
        "password": "StrongPass1",
    }, follow_redirects=False)
    assert response.status_code == 302

    with app.app_context():
        user = db.session.execute(db.select(User).where(User.username == "test.person")).scalar_one()
        assert user.check_password("StrongPass1")

    response = client.post("/auth/logout", follow_redirects=False)
    assert response.status_code == 302
    response = client.post("/auth/login", data={
        "identifier": "test.person",
        "password": "StrongPass1",
    }, follow_redirects=False)
    assert response.status_code == 302
    assert client.get("/").status_code == 200


def test_authenticated_navigation_pages(app, client):
    with app.app_context():
        user = User(username="nav.user", email="nav@example.com", display_name="Nav User")
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()

    client.post("/auth/login", data={"identifier": "nav.user", "password": "StrongPass1"})
    for route in ("/", "/explore", "/reels", "/direct", "/profile", "/create"):
        response = client.get(route)
        assert response.status_code == 200


def test_home_renders_post_profile_suggestion_links(app, client):
    with app.app_context():
        author = User(username="post.author", email="post.author@example.com", display_name="Post Author")
        author.set_password("StrongPass1")
        db.session.add(author)
        db.session.flush()
        post = Post(user_id=author.id, media_path="feed.jpg", caption="Feed post")
        db.session.add(post)
        db.session.commit()

    client.post("/auth/login", data={"identifier": "post.author", "password": "StrongPass1"})
    response = client.get("/")

    assert response.status_code == 200
    assert b"/profile/post.author" in response.data
