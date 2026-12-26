from io import BytesIO

from app.extensions import db
from app.models import Follow, Post, User


def create_user(app, username, email):
    with app.app_context():
        user = User(username=username, email=email, display_name=username.title())
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()
        return user.id


def login(client, username):
    return client.post("/auth/login", data={"identifier": username, "password": "StrongPass1"})


def test_profile_view_edit_and_search(app, client):
    user_id = create_user(app, "PhaseUser", "phase@example.com")
    login(client, "PhaseUser")

    response = client.get("/profile/phaseuser")
    assert response.status_code == 200
    assert b"PhaseUser" in response.data

    response = client.post("/profile/edit", data={
        "username": "phase_renamed",
        "display_name": "Phase Renamed",
        "bio": "A test bio",
        "website": "https://example.com",
    })
    assert response.status_code == 302
    with app.app_context():
        user = db.session.get(User, user_id)
        assert user.username == "phase_renamed"
        assert user.bio == "A test bio"

    response = client.get("/api/search?q=PHASE")
    assert response.status_code == 200
    assert response.get_json()["users"][0]["username"] == "phase_renamed"


def test_profile_picture_validation(app, client):
    create_user(app, "PictureUser", "picture@example.com")
    login(client, "PictureUser")
    response = client.post("/profile/edit", data={
        "username": "PictureUser",
        "display_name": "Picture User",
        "bio": "",
        "website": "",
        "profile_picture": (BytesIO(b"not an image"), "avatar.txt"),
    }, content_type="multipart/form-data")
    assert response.status_code == 400


def test_follow_unfollow_lists_and_duplicates(app, client):
    follower_id = create_user(app, "Follower", "follower@example.com")
    followed_id = create_user(app, "Followed", "followed@example.com")
    login(client, "Follower")

    assert client.post(f"/api/users/{followed_id}/follow").status_code == 200
    assert client.post(f"/api/users/{followed_id}/follow").status_code == 200
    with app.app_context():
        assert Follow.query.filter_by(follower_id=follower_id, followed_id=followed_id).count() == 1

    assert client.get(f"/users/{followed_id}/followers").status_code == 200
    assert client.get(f"/users/{follower_id}/following").status_code == 200
    assert client.delete(f"/api/users/{followed_id}/follow").status_code == 200


def test_self_follow_and_unauthorized_follow(app, client):
    user_id = create_user(app, "Solo", "solo@example.com")
    login(client, "Solo")
    assert client.post(f"/api/users/{user_id}/follow").status_code == 400

    client.post("/auth/logout")
    assert client.post(f"/api/users/{user_id}/follow").status_code == 302


def test_explore_and_caption_search(app, client):
    user_id = create_user(app, "ExploreUser", "explore@example.com")
    login(client, "ExploreUser")
    with app.app_context():
        db.session.add(Post(user_id=user_id, media_path="explore.jpg", caption="Mountain sunrise"))
        db.session.commit()

    response = client.get("/explore")
    assert response.status_code == 200
    assert b"explore.jpg" in response.data
    response = client.get("/api/search?q=mountain")
    assert response.status_code == 200
    assert response.get_json()["posts"][0]["caption"] == "Mountain sunrise"
