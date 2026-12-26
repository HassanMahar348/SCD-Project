from io import BytesIO

from app.extensions import db
from app.models import SavedPost, User


def create_user(app, username):
    with app.app_context():
        user = User(username=username, email=f"{username}@example.com", display_name=username.title())
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()
        return user.id


def login(client, username):
    return client.post("/auth/login", data={"identifier": username, "password": "StrongPass1"})


def test_settings_update_and_password_change(app, client):
    create_user(app, "SettingsOne")
    login(client, "SettingsOne")
    response = client.post("/settings", data={
        "username": "settings_new",
        "display_name": "Settings Updated",
        "bio": "Updated bio",
        "website": "https://example.com",
        "current_password": "StrongPass1",
        "new_password": "DifferentPass2",
    })
    assert response.status_code == 302
    with app.app_context():
        user = User.query.filter_by(username="settings_new").one()
        assert user.display_name == "Settings Updated"
        assert user.check_password("DifferentPass2")


def test_settings_password_requires_verification(app, client):
    create_user(app, "SettingsTwo")
    login(client, "SettingsTwo")
    response = client.post("/settings", data={
        "username": "SettingsTwo",
        "display_name": "Settings Two",
        "bio": "",
        "website": "",
        "current_password": "wrong",
        "new_password": "DifferentPass2",
    })
    assert response.status_code == 400


def test_saved_post_save_unsave_and_owner_only(app, client):
    owner = create_user(app, "SavedOwner")
    other = create_user(app, "SavedOther")
    login(client, "SavedOwner")
    with app.app_context():
        from app.models import Post
        post = Post(user_id=other, media_path="saved.jpg")
        db.session.add(post)
        db.session.commit()
        post_id = post.id

    assert client.post(f"/api/posts/{post_id}/save").status_code == 200
    assert client.post(f"/api/posts/{post_id}/save").get_json()["saved"] is True
    with app.app_context():
        assert SavedPost.query.filter_by(user_id=owner, post_id=post_id).count() == 1
    assert client.get("/profile/savedowner/saved").status_code == 200

    client.post("/auth/logout")
    login(client, "SavedOther")
    assert client.get("/profile/savedowner/saved").status_code == 403

    client.post("/auth/logout")
    login(client, "SavedOwner")
    assert client.delete(f"/api/posts/{post_id}/save").get_json()["saved"] is False


def test_settings_profile_picture_validation(app, client):
    create_user(app, "SettingsPic")
    login(client, "SettingsPic")
    response = client.post("/settings", data={
        "username": "SettingsPic",
        "display_name": "Settings Pic",
        "bio": "",
        "website": "",
        "profile_picture": (BytesIO(b"not image"), "avatar.txt"),
    }, content_type="multipart/form-data")
    assert response.status_code == 400
