from app.extensions import db
from app.models import Comment, ConversationParticipant, Follow, Message, Notification, Post, PostLike, User


def create_user(app, username):
    with app.app_context():
        user = User(username=username, email=f"{username}@example.com", display_name=username.title())
        user.set_password("StrongPass1")
        db.session.add(user)
        db.session.commit()
        return user.id


def login(client, username):
    return client.post("/auth/login", data={"identifier": username, "password": "StrongPass1"})


def test_conversation_create_duplicate_send_and_read(app, client):
    first = create_user(app, "DMOne")
    second = create_user(app, "DMTwo")
    login(client, "DMOne")
    response = client.post("/api/conversations", json={"user_id": second})
    assert response.status_code == 201
    conversation_id = response.get_json()["conversation"]["id"]

    duplicate = client.post("/api/conversations", json={"user_id": second})
    assert duplicate.status_code == 200
    assert duplicate.get_json()["conversation"]["id"] == conversation_id

    sent = client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "Hello"})
    assert sent.status_code == 201
    assert client.get(f"/api/conversations/{conversation_id}/messages").get_json()["messages"][0]["text"] == "Hello"
    assert client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "   "}).status_code == 400

    client.post("/auth/logout")
    login(client, "DMTwo")
    before = client.get(f"/api/conversations/{conversation_id}/messages")
    assert before.status_code == 200
    unread = client.get("/api/conversations").get_json()["unread"]
    assert unread == 1
    assert client.post(f"/api/conversations/{conversation_id}/read").status_code == 200
    assert client.get("/api/conversations").get_json()["unread"] == 0


def test_unauthorized_conversation_access(app, client):
    first = create_user(app, "DMAlpha")
    second = create_user(app, "DMBeta")
    outsider = create_user(app, "DMOutsider")
    login(client, "DMAlpha")
    conversation_id = client.post("/api/conversations", json={"user_id": second}).get_json()["conversation"]["id"]

    client.post("/auth/logout")
    login(client, "DMOutsider")
    assert client.get(f"/api/conversations/{conversation_id}/messages").status_code == 404
    assert client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "No"}).status_code == 404


def test_profile_starts_dm(app, client):
    create_user(app, "DMProfileOne")
    target = create_user(app, "DMProfileTwo")
    login(client, "DMProfileOne")
    response = client.get("/profile/dmprofiletwo")
    assert response.status_code == 200
    assert b"profile-message-button" in response.data
    assert client.post("/api/conversations", json={"user_id": target}).status_code == 201


def test_notifications_follow_like_comment(app, client):
    actor = create_user(app, "NotifyActor")
    recipient = create_user(app, "NotifyRecipient")
    login(client, "NotifyActor")
    assert client.post(f"/api/users/{recipient}/follow").status_code == 200

    with app.app_context():
        post = Post(user_id=recipient, media_path="post.jpg", caption="post")
        db.session.add(post)
        db.session.commit()
        post_id = post.id

    assert client.post(f"/api/posts/{post_id}/like").status_code == 200
    assert client.post(f"/api/posts/{post_id}/comments", json={"text": "Nice"}).status_code == 200

    client.post("/auth/logout")
    login(client, "NotifyRecipient")
    response = client.get("/api/notifications")
    assert response.status_code == 200
    data = response.get_json()
    types = {item["type"] for item in data["notifications"]}
    assert {"follow", "post_like", "post_comment"} <= types
    assert data["unread"] >= 3

    notification_id = data["notifications"][0]["id"]
    assert client.post(f"/api/notifications/{notification_id}/read").status_code == 200
    assert client.post("/api/notifications/read-all").status_code == 200


def test_no_self_notifications_and_notification_ownership(app, client):
    user = create_user(app, "NotifySelf")
    login(client, "NotifySelf")
    with app.app_context():
        post = Post(user_id=user, media_path="self.jpg")
        db.session.add(post)
        db.session.commit()
        post_id = post.id
    assert client.post(f"/api/posts/{post_id}/like").status_code == 200
    assert client.post(f"/api/posts/{post_id}/comments", json={"text": "mine"}).status_code == 200
    assert client.get("/api/notifications").get_json()["notifications"] == []

    other = create_user(app, "NotifyOther")
    with app.app_context():
        notification = Notification(recipient_id=other, actor_id=user, type="follow")
        db.session.add(notification)
        db.session.commit()
        notification_id = notification.id
    assert client.post(f"/api/notifications/{notification_id}/read").status_code == 403
