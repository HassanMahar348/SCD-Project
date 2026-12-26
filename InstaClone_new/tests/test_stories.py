import io
from datetime import datetime, timedelta, timezone

from PIL import Image

from app.extensions import db
from app.models import Story, StoryView, User


def login(client, app, username="story.user", email="story@example.com"):
    with app.app_context():
        user = User(username=username, email=email, display_name=username)
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    client.post("/auth/login", data={"identifier": username, "password": "StrongPass1"})
    return user_id


def image_upload(name="story.png"):
    stream = io.BytesIO()
    Image.new("RGB", (30, 40), "blue").save(stream, "PNG")
    stream.seek(0)
    return stream, name


def test_story_creation(app, client):
    login(client, app)
    stream, name = image_upload()
    response = client.post("/stories/create", data={"caption": "Hello", "media": (stream, name)}, content_type="multipart/form-data")
    assert response.status_code == 200
    with app.app_context():
        story = db.session.execute(db.select(Story)).scalar_one()
        assert story.media_type == "image"
        assert story.caption == "Hello"
        assert story.expires_at > story.created_at


def test_unauthorized_story_creation(client):
    stream, name = image_upload()
    response = client.post("/stories/create", data={"media": (stream, name)}, content_type="multipart/form-data")
    assert response.status_code == 302


def test_invalid_story_upload(app, client):
    login(client, app)
    response = client.post("/stories/create", data={"media": (io.BytesIO(b"bad"), "bad.txt")}, content_type="multipart/form-data")
    assert response.status_code == 400


def test_expiration_and_active_filter(app, client):
    user_id = login(client, app)
    with app.app_context():
        story = Story(user_id=user_id, media_path="expired.jpg", media_type="image", caption="expired")
        story.created_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=25)
        story.expires_at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=1)
        db.session.add(story)
        db.session.commit()
        story_id = story.id
    client.get("/")
    with app.app_context():
        assert db.session.get(Story, story_id).active is False
        assert Story.query.filter_by(active=True).count() == 0


def test_mark_seen_prevents_duplicate(app, client):
    user_id = login(client, app)
    with app.app_context():
        story = Story(user_id=user_id, media_path="seen.jpg", media_type="image")
        db.session.add(story)
        db.session.commit()
        story_id = story.id
    assert client.post(f"/api/stories/{story_id}/seen").get_json()["count"] == 1
    assert client.post(f"/api/stories/{story_id}/seen").get_json()["count"] == 1
    with app.app_context():
        assert StoryView.query.filter_by(story_id=story_id, user_id=user_id).count() == 1


def test_story_visibility_and_viewer(app, client, tmp_path):
    user_id = login(client, app)
    with app.app_context():
        story = Story(user_id=user_id, media_path="viewer.jpg", media_type="image")
        db.session.add(story)
        db.session.commit()
        story_id = story.id
    (tmp_path / "viewer.jpg").write_bytes(b"story media")
    assert client.get(f"/stories/viewer/{user_id}").status_code == 200
    assert b"Story viewer" in client.get(f"/stories/viewer/{user_id}").data
    assert client.get(f"/story-media/viewer.jpg").status_code == 200


def test_story_delete_permissions(app, client):
    owner_id = login(client, app, "owner", "owner@example.com")
    with app.app_context():
        story = Story(user_id=owner_id, media_path="delete.jpg", media_type="image")
        db.session.add(story)
        db.session.commit()
        story_id = story.id
    assert client.delete(f"/api/stories/{story_id}").status_code == 200
    with app.app_context():
        story = Story(user_id=owner_id, media_path="forbidden.jpg", media_type="image")
        db.session.add(story)
        db.session.commit()
        story_id = story.id
    client.post("/auth/logout")
    login(client, app, "other", "other@example.com")
    assert client.delete(f"/api/stories/{story_id}").status_code == 403
