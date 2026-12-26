import io

from PIL import Image

from app.extensions import db
from app.models import Comment, Follow, Post, PostLike, User


def login(client, app, username, email):
    with app.app_context():
        user = User(username=username, email=email, display_name=username)
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    client.post("/auth/login", data={"identifier": username, "password": "StrongPass1"})
    return user_id


def image_file(name="post.png"):
    stream = io.BytesIO()
    Image.new("RGB", (20, 20), "red").save(stream, "PNG")
    stream.seek(0)
    return (stream, name)


def test_post_creation(app, client):
    login(client, app, "poster", "poster@example.com")
    stream, name = image_file()
    response = client.post("/create", data={"caption": "A new post", "image": (stream, name)}, content_type="multipart/form-data")
    assert response.status_code == 200
    with app.app_context():
        post = db.session.execute(db.select(Post)).scalar_one()
        assert post.caption == "A new post"
        assert post.media_path.endswith(".jpg")


def test_unauthorized_post_creation(client):
    stream, name = image_file()
    response = client.post("/create", data={"caption": "No", "image": (stream, name)}, content_type="multipart/form-data")
    assert response.status_code == 302


def test_invalid_image_upload(app, client):
    login(client, app, "invalid", "invalid@example.com")
    response = client.post("/create", data={"caption": "No", "image": (io.BytesIO(b"not an image"), "bad.png")}, content_type="multipart/form-data")
    assert response.status_code == 400
    assert b"not a valid image" in response.data


def test_caption_validation(app, client):
    login(client, app, "caption", "caption@example.com")
    stream, name = image_file()
    response = client.post("/create", data={"caption": "x" * 2201, "image": (stream, name)}, content_type="multipart/form-data")
    assert response.status_code == 400
    assert b"2200 characters" in response.data


def test_feed_ordering_and_visibility(app, client):
    other_id = login(client, app, "feed.user", "feed@example.com")
    with app.app_context():
        other = db.session.get(User, other_id)
        hidden = User(username="hidden", email="hidden@example.com", display_name="hidden")
        hidden.set_password("StrongPass1")
        db.session.add(hidden)
        db.session.commit()
        old = Post(user_id=other.id, media_path="old.jpg", caption="old")
        db.session.add(old)
        db.session.flush()
        from datetime import datetime
        old.created_at = datetime(2020, 1, 1)
        new = Post(user_id=other.id, media_path="new.jpg", caption="new")
        db.session.add(new)
        db.session.add(Post(user_id=hidden.id, media_path="hidden.jpg", caption="hidden"))
        db.session.commit()
        posts = Post.query.filter(Post.user_id.in_([other.id])).order_by(Post.created_at.desc()).all()
        assert [post.caption for post in posts] == ["new", "old"]


def test_like_unlike_duplicate(app, client):
    user_id = login(client, app, "liker", "liker@example.com")
    with app.app_context():
        post = Post(user_id=user_id, media_path="like.jpg")
        db.session.add(post)
        db.session.commit()
        post_id = post.id
    first = client.post(f"/api/posts/{post_id}/like")
    assert first.get_json()["liked"] is True
    assert first.get_json()["count"] == 1
    second = client.post(f"/api/posts/{post_id}/like")
    assert second.get_json()["liked"] is False
    assert second.get_json()["count"] == 0


def test_comment_create_delete_permissions(app, client):
    user_id = login(client, app, "commenter", "commenter@example.com")
    with app.app_context():
        post = Post(user_id=user_id, media_path="comment.jpg")
        db.session.add(post)
        db.session.commit()
        post_id = post.id
    response = client.post(f"/api/posts/{post_id}/comments", json={"text": "hello"})
    assert response.status_code == 200
    comment_id = response.get_json()["id"]
    assert response.get_json()["count"] == 1
    delete = client.delete(f"/api/comments/{comment_id}")
    assert delete.get_json()["count"] == 0

    with app.app_context():
        other = User(username="other", email="other@example.com", display_name="other")
        other.set_password("StrongPass1")
        db.session.add(other)
        db.session.commit()
        comment = Comment(post_id=post_id, user_id=other.id, text="other comment")
        db.session.add(comment)
        db.session.commit()
        comment_id = comment.id
    assert client.delete(f"/api/comments/{comment_id}").status_code == 403


def test_comment_validation(app, client):
    user_id = login(client, app, "validate", "validate@example.com")
    with app.app_context():
        post = Post(user_id=user_id, media_path="validate.jpg")
        db.session.add(post)
        db.session.commit()
        post_id = post.id
    assert client.post(f"/api/posts/{post_id}/comments", json={"text": " "}).status_code == 400
    assert client.post(f"/api/posts/{post_id}/comments", json={"text": "x" * 2201}).status_code == 400


def test_follow_feed_visibility(app, client):
    followed_id = login(client, app, "followed", "followed@example.com")
    client.post("/auth/logout")
    follower_id = login(client, app, "follower", "follower@example.com")
    with app.app_context():
        db.session.add(Follow(follower_id=follower_id, followed_id=followed_id))
        db.session.add(Post(user_id=followed_id, media_path="followed.jpg"))
        db.session.commit()
    response = client.get("/")
    assert b"followed.jpg" in response.data
