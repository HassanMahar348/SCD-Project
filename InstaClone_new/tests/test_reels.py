from io import BytesIO

from app.extensions import db
from app.models import Reel, ReelLike, User


def create_user(app, username):
    with app.app_context():
        user = User(username=username, email=f"{username}@example.com", display_name=username.title())
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()
        return user.id


def login(client, username):
    return client.post("/auth/login", data={"identifier": username, "password": "StrongPass1"})


def test_reel_creation_feed_and_share(app, client):
    create_user(app, "ReelCreator")
    login(client, "ReelCreator")
    response = client.post("/reels/upload", data={
        "caption": "Test reel",
        "duration": "12.5",
        "video": (BytesIO(b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom"), "clip.mp4"),
    }, content_type="multipart/form-data")
    assert response.status_code == 200
    reel_id = response.get_json()["reel_id"]

    response = client.get("/reels")
    assert response.status_code == 200
    assert b"Test reel" in response.data

    response = client.get(f"/reels/share/{reel_id}")
    assert response.status_code == 200
    assert f"/reels/share/{reel_id}" in response.get_json()["url"]


def test_unauthorized_reel_upload_and_invalid_video(app, client):
    create_user(app, "ReelUser")
    response = client.post("/reels/upload", data={
        "video": (BytesIO(b"invalid"), "clip.mp4"),
    }, content_type="multipart/form-data")
    assert response.status_code == 302

    login(client, "ReelUser")
    response = client.post("/reels/upload", data={
        "video": (BytesIO(b"not a video"), "clip.mp4"),
    }, content_type="multipart/form-data")
    assert response.status_code == 400


def test_reel_like_duplicate_and_unlike(app, client):
    user_id = create_user(app, "ReelLiker")
    login(client, "ReelLiker")
    with app.app_context():
        reel = Reel(user_id=user_id, video_path="seed.mp4", caption="Seed")
        db.session.add(reel)
        db.session.commit()
        reel_id = reel.id

    assert client.post(f"/api/reels/{reel_id}/like").status_code == 200
    assert client.post(f"/api/reels/{reel_id}/like").get_json()["count"] == 1
    with app.app_context():
        assert ReelLike.query.filter_by(reel_id=reel_id, user_id=user_id).count() == 1

    response = client.delete(f"/api/reels/{reel_id}/like")
    assert response.status_code == 200
    assert response.get_json()["count"] == 0


def test_reel_delete_permissions(app, client):
    owner_id = create_user(app, "ReelOwner")
    other_id = create_user(app, "ReelOther")
    login(client, "ReelOwner")
    with app.app_context():
        reel = Reel(user_id=owner_id, video_path="owner.mp4")
        db.session.add(reel)
        db.session.commit()
        reel_id = reel.id

    client.post("/auth/logout")
    login(client, "ReelOther")
    assert client.delete(f"/api/reels/{reel_id}").status_code == 403

    client.post("/auth/logout")
    login(client, "ReelOwner")
    assert client.delete(f"/api/reels/{reel_id}").status_code == 200
