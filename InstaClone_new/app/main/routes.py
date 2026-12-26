import io
import os
import re
import uuid
from datetime import datetime, timezone
from urllib.parse import urlparse

from flask import abort, current_app, flash, jsonify, redirect, render_template, send_from_directory, url_for
from flask_login import current_user, login_required
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import desc, or_
from sqlalchemy.exc import IntegrityError
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import Comment, Conversation, ConversationParticipant, Follow, Message, Notification, Post, PostLike, Reel, ReelLike, SavedPost, Story, StoryView, User
from flask import request

from app.main import main_bp


@main_bp.route("/")
@login_required
def home():
    followed_ids = db.session.query(Follow.followed_id).filter(Follow.follower_id == current_user.id)
    posts = Post.query.filter((Post.user_id == current_user.id) | (Post.user_id.in_(followed_ids))).order_by(desc(Post.created_at)).all()
    expire_stories()
    story_ids = db.session.query(Story.user_id).filter(
        Story.active.is_(True),
        Story.expires_at > datetime.now(timezone.utc).replace(tzinfo=None),
        (Story.user_id == current_user.id) | (Story.user_id.in_(followed_ids)),
    ).distinct()
    story_users = User.query.filter(User.id.in_(story_ids)).all()
    seen_story_ids = {view.story_id for view in StoryView.query.filter_by(user_id=current_user.id).all()}
    unseen_user_ids = {
        story.user_id for story in Story.query.filter(Story.user_id.in_([u.id for u in story_users]), Story.active.is_(True)).all()
        if not story.views or not seen_story_ids.intersection(view.story_id for view in story.views)
    }
    saved_ids = {saved.post_id for saved in SavedPost.query.filter_by(user_id=current_user.id).all()}
    followed_user_ids = {row.followed_id for row in db.session.query(Follow.followed_id).filter(Follow.follower_id == current_user.id).all()}
    suggested_users = User.query.filter(
        User.id != current_user.id,
        ~User.id.in_(followed_user_ids),
    ).order_by(User.created_at.desc()).limit(5).all()
    return render_template("main/home.html", posts=posts, story_users=story_users,
                           seen_user_ids=set(u.id for u in story_users) - unseen_user_ids, saved_ids=saved_ids,
                           suggested_users=suggested_users)


@main_bp.route("/explore")
@login_required
def explore():
    posts = Post.query.order_by(desc(Post.created_at)).limit(60).all()
    return render_template("main/explore.html", posts=posts)


@main_bp.route("/reels")
@login_required
def reels():
    reels_list = Reel.query.order_by(desc(Reel.created_at)).all()
    liked_ids = {like.reel_id for like in ReelLike.query.filter_by(user_id=current_user.id).all()}
    return render_template("main/reels.html", reels=reels_list, liked_ids=liked_ids)


@main_bp.route("/reels/upload", methods=["POST"])
@login_required
def upload_reel():
    upload = request.files.get("video")
    if not upload or not upload.filename:
        return jsonify({"error": "Choose a video to upload."}), 400
    name = secure_filename(upload.filename)
    extension = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if extension not in current_app.config["ALLOWED_REEL_EXTENSIONS"]:
        return jsonify({"error": "Use an MP4 or WebM video."}), 400
    upload.stream.seek(0, os.SEEK_END)
    size = upload.stream.tell()
    upload.stream.seek(0)
    if size <= 0 or size > current_app.config["MAX_REEL_SIZE"]:
        return jsonify({"error": "Video is empty or larger than 100 MB."}), 400

    header = upload.stream.read(32)
    upload.stream.seek(0)
    is_mp4 = b"ftyp" in header[:32]
    is_webm = header.startswith(b"\x1a\x45\xdf\xa3")
    if (extension == "mp4" and not is_mp4) or (extension == "webm" and not is_webm):
        return jsonify({"error": "The file contents do not match a valid MP4 or WebM video."}), 400

    caption = (request.form.get("caption") or "").strip()
    if len(caption) > 2200:
        return jsonify({"error": "Caption must be 2200 characters or fewer."}), 400
    duration = request.form.get("duration", type=float)
    if duration is not None and (duration < 0 or duration > 3600):
        return jsonify({"error": "Invalid video duration."}), 400

    upload_dir = os.path.abspath(current_app.config["UPLOAD_FOLDER"])
    os.makedirs(upload_dir, exist_ok=True)
    filename = f"reel-{uuid.uuid4().hex}.{extension}"
    upload.save(os.path.join(upload_dir, filename))
    reel = Reel(user_id=current_user.id, video_path=filename, caption=caption or None, duration=duration)
    db.session.add(reel)
    db.session.commit()
    return jsonify({"success": True, "reel_id": reel.id, "url": url_for("main.reel_media", filename=filename)})


@main_bp.route("/reel-media/<path:filename>")
@login_required
def reel_media(filename):
    safe_name = os.path.basename(filename)
    if safe_name != filename or not Reel.query.filter_by(video_path=safe_name).first():
        abort(404)
    response = send_from_directory(os.path.abspath(current_app.config["UPLOAD_FOLDER"]), safe_name)
    return response


@main_bp.route("/api/reels/<int:reel_id>/like", methods=["POST", "DELETE"])
@login_required
def toggle_reel_like(reel_id):
    reel = db.session.get(Reel, reel_id)
    if not reel:
        abort(404)
    like = db.session.get(ReelLike, (current_user.id, reel_id))
    if request.method == "DELETE":
        if like:
            db.session.delete(like)
            db.session.commit()
        liked = False
    else:
        if like:
            liked = True
        else:
            db.session.add(ReelLike(user_id=current_user.id, reel_id=reel_id))
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
            liked = True
    return jsonify({"liked": liked, "count": ReelLike.query.filter_by(reel_id=reel_id).count()})


@main_bp.route("/api/reels/<int:reel_id>", methods=["DELETE"])
@login_required
def delete_reel(reel_id):
    reel = db.session.get(Reel, reel_id)
    if not reel:
        abort(404)
    if reel.user_id != current_user.id:
        abort(403)
    filename = reel.video_path
    db.session.delete(reel)
    db.session.commit()
    try:
        os.remove(os.path.join(os.path.abspath(current_app.config["UPLOAD_FOLDER"]), filename))
    except FileNotFoundError:
        pass
    return jsonify({"deleted": True})


@main_bp.route("/reels/share/<int:reel_id>")
@login_required
def reel_share(reel_id):
    reel = db.session.get(Reel, reel_id)
    if not reel:
        abort(404)
    return jsonify({"url": url_for("main.reel_share", reel_id=reel_id, _external=True)})


@main_bp.route("/direct")
@login_required
def messages():
    return render_template("main/messages.html")


@main_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        display_name = (request.form.get("display_name") or "").strip()
        bio = (request.form.get("bio") or "").strip()
        website = (request.form.get("website") or "").strip()
        current_password = request.form.get("current_password") or ""
        new_password = request.form.get("new_password") or ""
        if not re.fullmatch(r"[A-Za-z0-9._]+", username) or not 3 <= len(username) <= 30:
            return render_template("main/settings.html", error="Enter a valid 3-30 character username."), 400
        if not display_name or len(display_name) > 80 or len(bio) > 160 or len(website) > 255:
            return render_template("main/settings.html", error="One or more profile fields are invalid."), 400
        if User.query.filter(User.id != current_user.id, db.func.lower(User.username) == username.lower()).first():
            return render_template("main/settings.html", error="That username is already taken."), 400
        if website and urlparse(website).scheme not in ("http", "https"):
            return render_template("main/settings.html", error="Website must use http or https."), 400
        if new_password:
            if not current_user.check_password(current_password):
                return render_template("main/settings.html", error="Current password is incorrect."), 400
            if len(new_password) < 8:
                return render_template("main/settings.html", error="New password must be at least 8 characters."), 400

        upload = request.files.get("profile_picture")
        if upload and upload.filename:
            filename = secure_filename(upload.filename)
            extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
            if extension not in {"jpg", "jpeg", "png", "gif", "webp"}:
                return render_template("main/settings.html", error="Use a JPG, PNG, GIF, or WebP image."), 400
            try:
                upload.stream.seek(0)
                image = Image.open(upload.stream)
                image.verify()
                upload.stream.seek(0)
                image = Image.open(upload.stream)
                image = ImageOps.exif_transpose(image)
                image.thumbnail((800, 800))
            except (UnidentifiedImageError, OSError, ValueError):
                return render_template("main/settings.html", error="Profile picture is not a valid image."), 400
            upload_dir = os.path.abspath(current_app.config["UPLOAD_FOLDER"])
            os.makedirs(upload_dir, exist_ok=True)
            picture_name = f"profile-{uuid.uuid4().hex}.jpg"
            if image.mode not in ("RGB", "L"):
                image = image.convert("RGB")
            image.save(os.path.join(upload_dir, picture_name), "JPEG", quality=88, optimize=True)
            current_user.profile_picture = picture_name

        current_user.username = username
        current_user.display_name = display_name
        current_user.bio = bio or None
        current_user.website = website or None
        if new_password:
            current_user.set_password(new_password)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return render_template("main/settings.html", error="That username is already taken."), 400
        flash("Account settings updated.", "success")
        return redirect(url_for("main.settings"))
    return render_template("main/settings.html")


@main_bp.route("/profile")
@login_required
def profile():
    return profile_view(current_user.username)


@main_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        display_name = (request.form.get("display_name") or "").strip()
        bio = (request.form.get("bio") or "").strip()
        website = (request.form.get("website") or "").strip()
        if not username or len(username) > 30 or not display_name or len(display_name) > 80:
            return render_template("main/profile_edit.html", error="Provide a valid username and display name."), 400
        if not re.fullmatch(r"[A-Za-z0-9._]+", username):
            return render_template("main/profile_edit.html", error="Usernames may contain letters, numbers, periods, and underscores."), 400
        if len(bio) > 160 or len(website) > 255:
            return render_template("main/profile_edit.html", error="Bio or website is too long."), 400
        if website and urlparse(website).scheme not in ("http", "https"):
            return render_template("main/profile_edit.html", error="Website must use http or https."), 400
        if User.query.filter(User.id != current_user.id, db.func.lower(User.username) == username.lower()).first():
            return render_template("main/profile_edit.html", error="That username is already taken."), 400

        upload = request.files.get("profile_picture")
        if upload and upload.filename:
            original_name = secure_filename(upload.filename)
            extension = original_name.rsplit(".", 1)[-1].lower() if "." in original_name else ""
            if extension not in {"jpg", "jpeg", "png", "gif", "webp"}:
                return render_template("main/profile_edit.html", error="Use a JPG, PNG, GIF, or WebP image."), 400
            try:
                upload.stream.seek(0)
                image = Image.open(upload.stream)
                image.verify()
                upload.stream.seek(0)
                image = Image.open(upload.stream)
                image = ImageOps.exif_transpose(image)
                image.thumbnail((800, 800))
            except (UnidentifiedImageError, OSError, ValueError):
                return render_template("main/profile_edit.html", error="The selected file is not a valid image."), 400
            upload_dir = os.path.abspath(current_app.config["UPLOAD_FOLDER"])
            os.makedirs(upload_dir, exist_ok=True)
            filename = f"profile-{uuid.uuid4().hex}.jpg"
            if image.mode not in ("RGB", "L"):
                image = image.convert("RGB")
            try:
                image.save(os.path.join(upload_dir, filename), "JPEG", quality=88, optimize=True)
            except OSError:
                return render_template("main/profile_edit.html", error="The profile picture could not be processed."), 400
            current_user.profile_picture = filename

        current_user.username = username
        current_user.display_name = display_name
        current_user.bio = bio or None
        current_user.website = website or None
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return render_template("main/profile_edit.html", error="That username is already taken."), 400
        flash("Profile updated.", "success")
        return redirect(url_for("main.profile_view", username=username))
    return render_template("main/profile_edit.html")


@main_bp.route("/profile/<username>")
@login_required
def profile_view(username):
    user = User.query.filter(db.func.lower(User.username) == username.lower()).first()
    if not user:
        abort(404)
    posts = Post.query.filter_by(user_id=user.id).order_by(desc(Post.created_at)).all()
    follower_count = Follow.query.filter_by(followed_id=user.id).count()
    following_count = Follow.query.filter_by(follower_id=user.id).count()
    is_following = bool(Follow.query.filter_by(follower_id=current_user.id, followed_id=user.id).first())
    return render_template("main/profile.html", profile_user=user, posts=posts, follower_count=follower_count,
                           following_count=following_count, is_following=is_following)


@main_bp.route("/profile/<username>/saved")
@login_required
def saved_posts(username):
    user = User.query.filter(db.func.lower(User.username) == username.lower()).first()
    if not user:
        abort(404)
    if user.id != current_user.id:
        abort(403)
    posts = [saved.post for saved in SavedPost.query.filter_by(user_id=current_user.id).order_by(desc(SavedPost.created_at)).all()]
    return render_template("main/saved_posts.html", posts=posts)


@main_bp.route("/api/posts/<int:post_id>/save", methods=["POST", "DELETE"])
@login_required
def save_post(post_id):
    post = db.session.get(Post, post_id)
    if not post:
        abort(404)
    saved = db.session.get(SavedPost, (current_user.id, post_id))
    if request.method == "DELETE":
        if saved:
            db.session.delete(saved)
            db.session.commit()
        return jsonify({"saved": False})
    if not saved:
        db.session.add(SavedPost(user_id=current_user.id, post_id=post_id))
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
    return jsonify({"saved": True})


@main_bp.route("/create")
@login_required
def create():
    return render_template("main/create.html")


@main_bp.route("/create", methods=["POST"])
@login_required
def create_post():
    caption = (request.form.get("caption") or "").strip()
    if len(caption) > 2200:
        return render_template("main/create.html", error="Caption must be 2200 characters or fewer."), 400
    upload = request.files.get("image")
    if not upload or not upload.filename:
        return render_template("main/create.html", error="Choose an image to upload."), 400

    original_name = secure_filename(upload.filename)
    extension = original_name.rsplit(".", 1)[-1].lower() if "." in original_name else ""
    if extension not in current_app.config["ALLOWED_POST_EXTENSIONS"]:
        return render_template("main/create.html", error="Use a JPG, PNG, GIF, or WebP image."), 400

    try:
        upload.stream.seek(0)
        image = Image.open(upload.stream)
        image.verify()
        upload.stream.seek(0)
        image = Image.open(upload.stream)
        image = ImageOps.exif_transpose(image)
        image.thumbnail((current_app.config["MAX_POST_IMAGE_PIXELS"], current_app.config["MAX_POST_IMAGE_PIXELS"]))
    except (UnidentifiedImageError, OSError, ValueError):
        return render_template("main/create.html", error="The selected file is not a valid image."), 400

    upload_dir = os.path.abspath(current_app.config["UPLOAD_FOLDER"])
    os.makedirs(upload_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.jpg"
    if image.mode not in ("RGB", "L"):
        image = image.convert("RGB")
    try:
        image.save(os.path.join(upload_dir, filename), "JPEG", quality=88, optimize=True)
    except OSError:
        return render_template("main/create.html", error="The image could not be processed."), 400

    post = Post(user_id=current_user.id, media_path=filename, caption=caption or None)
    db.session.add(post)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return render_template("main/create.html", error="The post could not be created."), 500
    return jsonify({"success": True, "post_id": post.id})


@main_bp.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename):
    safe_name = os.path.basename(filename)
    if safe_name != filename:
        abort(404)
    return send_from_directory(os.path.abspath(current_app.config["UPLOAD_FOLDER"]), safe_name)


@main_bp.route("/api/posts/<int:post_id>/like", methods=["POST"])
@login_required
def toggle_like(post_id):
    post = db.session.get(Post, post_id)
    if not post:
        abort(404)
    like = db.session.get(PostLike, (current_user.id, post_id))
    if like:
        db.session.delete(like)
        liked = False
    else:
        db.session.add(PostLike(user_id=current_user.id, post_id=post_id))
        liked = True
    db.session.commit()
    if liked and post.user_id != current_user.id:
        if not Notification.query.filter_by(recipient_id=post.user_id, actor_id=current_user.id, type="post_like", related_object_id=post_id).first():
            db.session.add(Notification(recipient_id=post.user_id, actor_id=current_user.id, type="post_like", related_object_id=post_id))
            db.session.commit()
    return jsonify({"liked": liked, "count": PostLike.query.filter_by(post_id=post_id).count()})


@main_bp.route("/api/posts/<int:post_id>/comments", methods=["POST"])
@login_required
def add_comment(post_id):
    post = db.session.get(Post, post_id)
    if not post:
        abort(404)
    text = (request.json.get("text") if request.is_json else request.form.get("text") or "").strip()
    if not text or len(text) > 2200:
        return jsonify({"error": "Comment must be between 1 and 2200 characters."}), 400
    comment = Comment(post_id=post_id, user_id=current_user.id, text=text)
    db.session.add(comment)
    db.session.commit()
    if post.user_id != current_user.id:
        db.session.add(Notification(recipient_id=post.user_id, actor_id=current_user.id, type="post_comment", related_object_id=post_id))
        db.session.commit()
    return jsonify({"id": comment.id, "text": comment.text, "count": Comment.query.filter_by(post_id=post_id).count(), "author": current_user.username})


@main_bp.route("/api/comments/<int:comment_id>", methods=["DELETE"])
@login_required
def delete_comment(comment_id):
    comment = db.session.get(Comment, comment_id)
    if not comment:
        abort(404)
    if comment.user_id != current_user.id:
        abort(403)
    post_id = comment.post_id
    db.session.delete(comment)
    db.session.commit()
    return jsonify({"deleted": True, "count": Comment.query.filter_by(post_id=post_id).count()})


def expire_stories():
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    Story.query.filter(Story.active.is_(True), Story.expires_at <= now).update({Story.active: False}, synchronize_session=False)
    db.session.commit()


@main_bp.route("/stories/create")
@login_required
def story_create_page():
    expire_stories()
    return render_template("main/story_create.html")


@main_bp.route("/stories/create", methods=["POST"])
@login_required
def create_story():
    expire_stories()
    caption = (request.form.get("caption") or "").strip()
    if len(caption) > 500:
        return render_template("main/story_create.html", error="Caption must be 500 characters or fewer."), 400
    upload = request.files.get("media")
    if not upload or not upload.filename:
        return render_template("main/story_create.html", error="Choose an image or video."), 400
    name = secure_filename(upload.filename)
    extension = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    upload_dir = os.path.abspath(current_app.config["UPLOAD_FOLDER"])
    os.makedirs(upload_dir, exist_ok=True)

    if extension in current_app.config["ALLOWED_STORY_IMAGE_EXTENSIONS"]:
        media_type = "image"
        try:
            upload.stream.seek(0)
            image = Image.open(upload.stream)
            image.verify()
            upload.stream.seek(0)
            image = Image.open(upload.stream)
            image = ImageOps.exif_transpose(image)
            image.thumbnail((1080, 1920))
        except (UnidentifiedImageError, OSError, ValueError):
            return render_template("main/story_create.html", error="The selected file is not a valid image."), 400
        filename = f"{uuid.uuid4().hex}.jpg"
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        try:
            image.save(os.path.join(upload_dir, filename), "JPEG", quality=88, optimize=True)
        except OSError:
            return render_template("main/story_create.html", error="The image could not be processed."), 400
    elif extension in current_app.config["ALLOWED_STORY_VIDEO_EXTENSIONS"]:
        media_type = "video"
        filename = f"{uuid.uuid4().hex}.{extension}"
        upload.save(os.path.join(upload_dir, filename))
    else:
        return render_template("main/story_create.html", error="Use JPG, PNG, GIF, WebP, MP4, or WebM media."), 400

    story = Story(user_id=current_user.id, media_path=filename, media_type=media_type, caption=caption or None)
    db.session.add(story)
    db.session.commit()
    return jsonify({"success": True, "story_id": story.id})


@main_bp.route("/story-media/<path:filename>")
@login_required
def story_media(filename):
    expire_stories()
    safe_name = os.path.basename(filename)
    story = Story.query.filter_by(media_path=safe_name, active=True).filter(Story.expires_at > datetime.now(timezone.utc).replace(tzinfo=None)).first()
    if not story or safe_name != filename:
        abort(404)
    return send_from_directory(os.path.abspath(current_app.config["UPLOAD_FOLDER"]), safe_name)


@main_bp.route("/stories/viewer/<int:user_id>")
@login_required
def story_viewer(user_id):
    expire_stories()
    owner = db.session.get(User, user_id)
    if not owner:
        abort(404)
    if owner.id != current_user.id and not Follow.query.filter_by(follower_id=current_user.id, followed_id=owner.id).first():
        abort(403)
    stories = Story.query.filter_by(user_id=user_id, active=True).filter(Story.expires_at > datetime.now(timezone.utc).replace(tzinfo=None)).order_by(Story.created_at).all()
    if not stories:
        abort(404)
    return render_template("main/story_viewer.html", owner=owner, stories=stories)


@main_bp.route("/api/stories/<int:story_id>/seen", methods=["POST"])
@login_required
def mark_story_seen(story_id):
    expire_stories()
    story = db.session.get(Story, story_id)
    if not story or not story.active or story.expires_at <= datetime.now(timezone.utc).replace(tzinfo=None):
        abort(404)
    if story.user_id != current_user.id and not Follow.query.filter_by(follower_id=current_user.id, followed_id=story.user_id).first():
        abort(403)
    if not db.session.get(StoryView, (story_id, current_user.id)):
        db.session.add(StoryView(story_id=story_id, user_id=current_user.id))
        db.session.commit()
    return jsonify({"seen": True, "count": StoryView.query.filter_by(story_id=story_id).count()})


@main_bp.route("/api/stories/<int:story_id>", methods=["DELETE"])
@login_required
def delete_story(story_id):
    story = db.session.get(Story, story_id)
    if not story:
        abort(404)
    if story.user_id != current_user.id:
        abort(403)
    db.session.delete(story)
    db.session.commit()
    try:
        os.remove(os.path.join(os.path.abspath(current_app.config["UPLOAD_FOLDER"]), story.media_path))
    except FileNotFoundError:
        pass
    return jsonify({"deleted": True})


def _follow_response(target):
    return jsonify({
        "following": bool(Follow.query.filter_by(follower_id=current_user.id, followed_id=target.id).first()),
        "followers": Follow.query.filter_by(followed_id=target.id).count(),
    })


@main_bp.route("/api/users/<int:user_id>/follow", methods=["POST"])
@main_bp.route("/api/follow/<int:user_id>", methods=["POST"])
@login_required
def follow_user(user_id):
    target = db.session.get(User, user_id)
    if not target:
        abort(404)
    if target.id == current_user.id:
        return jsonify({"error": "You cannot follow yourself."}), 400
    if not Follow.query.filter_by(follower_id=current_user.id, followed_id=target.id).first():
        db.session.add(Follow(follower_id=current_user.id, followed_id=target.id))
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
    if not Notification.query.filter_by(recipient_id=target.id, actor_id=current_user.id, type="follow", related_object_id=current_user.id).first():
        db.session.add(Notification(recipient_id=target.id, actor_id=current_user.id, type="follow", related_object_id=current_user.id))
        db.session.commit()
    return _follow_response(target)


@main_bp.route("/api/users/<int:user_id>/follow", methods=["DELETE"])
@main_bp.route("/api/unfollow/<int:user_id>", methods=["POST"])
@login_required
def unfollow_user(user_id):
    target = db.session.get(User, user_id)
    if not target:
        abort(404)
    relationship = Follow.query.filter_by(follower_id=current_user.id, followed_id=target.id).first()
    if relationship:
        db.session.delete(relationship)
        db.session.commit()
    return _follow_response(target)


@main_bp.route("/users/<int:user_id>/followers")
@main_bp.route("/profile/<username>/followers")
@login_required
def followers_list(user_id=None, username=None):
    user = db.session.get(User, user_id) if user_id is not None else User.query.filter(db.func.lower(User.username) == username.lower()).first()
    if not user:
        abort(404)
    ids = [row.follower_id for row in Follow.query.filter_by(followed_id=user.id).all()]
    users = User.query.filter(User.id.in_(ids)).all() if ids else []
    return render_template("main/follow_list.html", profile_user=user, users=users, list_title="Followers")


@main_bp.route("/users/<int:user_id>/following")
@main_bp.route("/profile/<username>/following")
@login_required
def following_list(user_id=None, username=None):
    user = db.session.get(User, user_id) if user_id is not None else User.query.filter(db.func.lower(User.username) == username.lower()).first()
    if not user:
        abort(404)
    ids = [row.followed_id for row in Follow.query.filter_by(follower_id=user.id).all()]
    users = User.query.filter(User.id.in_(ids)).all() if ids else []
    return render_template("main/follow_list.html", profile_user=user, users=users, list_title="Following")


@main_bp.route("/api/search")
@login_required
def search():
    query = (request.args.get("q") or "").strip()
    if not query:
        return jsonify({"users": [], "posts": []})
    if len(query) > 100:
        return jsonify({"error": "Search query is too long."}), 400
    pattern = f"%{query}%"
    users = User.query.filter(or_(db.func.lower(User.username).like(pattern.lower()),
                                   db.func.lower(User.display_name).like(pattern.lower()))).limit(20).all()
    posts = Post.query.filter(db.func.lower(Post.caption).like(pattern.lower())).limit(20).all()
    return jsonify({
        "users": [{"id": u.id, "username": u.username, "display_name": u.display_name,
                   "profile_picture": u.profile_picture} for u in users],
        "posts": [{"id": p.id, "caption": p.caption or "", "media_path": p.media_path,
                   "username": p.author.username} for p in posts],
    })


@main_bp.route("/posts/<int:post_id>")
@login_required
def post_detail(post_id):
    post = db.session.get(Post, post_id)
    if not post:
        abort(404)
    return render_template("main/post_detail.html", post=post)


def _participant(conversation_id):
    return ConversationParticipant.query.filter_by(conversation_id=conversation_id, user_id=current_user.id).first()


def _iso(value):
    return value.isoformat() + "Z" if value else None


@main_bp.route("/api/conversations")
@login_required
def conversations_list():
    conversation_ids = [p.conversation_id for p in ConversationParticipant.query.filter_by(user_id=current_user.id).all()]
    data = []
    for conversation in Conversation.query.filter(Conversation.id.in_(conversation_ids)).order_by(desc(Conversation.updated_at)).all() if conversation_ids else []:
        participants = ConversationParticipant.query.filter_by(conversation_id=conversation.id).all()
        other = next((p.user for p in participants if p.user_id != current_user.id), None)
        last = Message.query.filter_by(conversation_id=conversation.id).order_by(desc(Message.created_at)).first()
        unread = Message.query.filter_by(conversation_id=conversation.id).filter(Message.sender_id != current_user.id, Message.read_at.is_(None)).count()
        data.append({
            "id": conversation.id,
            "participant": {"id": other.id, "username": other.username, "profile_picture": other.profile_picture} if other else None,
            "last_message": last.text if last else None,
            "last_at": _iso(last.created_at if last else conversation.updated_at),
            "unread": unread,
        })
    return jsonify({"conversations": data, "unread": sum(item["unread"] for item in data)})


@main_bp.route("/api/conversations", methods=["POST"])
@login_required
def conversations_create():
    payload = request.get_json(silent=True) or request.form
    try:
        user_id = int(payload.get("user_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "A valid user ID is required."}), 400
    if user_id == current_user.id:
        return jsonify({"error": "A conversation cannot include only yourself."}), 400
    other = db.session.get(User, user_id)
    if not other:
        return jsonify({"error": "User not found."}), 404

    own_ids = {p.conversation_id for p in ConversationParticipant.query.filter_by(user_id=current_user.id).all()}
    for conversation_id in own_ids:
        participants = ConversationParticipant.query.filter_by(conversation_id=conversation_id).all()
        if {p.user_id for p in participants} == {current_user.id, user_id}:
            return jsonify({"conversation": {"id": conversation_id}, "created": False})

    conversation = Conversation(updated_at=datetime.now(timezone.utc).replace(tzinfo=None))
    db.session.add(conversation)
    db.session.flush()
    db.session.add_all([
        ConversationParticipant(conversation_id=conversation.id, user_id=current_user.id),
        ConversationParticipant(conversation_id=conversation.id, user_id=user_id),
    ])
    db.session.commit()
    return jsonify({"conversation": {"id": conversation.id}, "created": True}), 201


@main_bp.route("/api/conversations/<int:conversation_id>/messages")
@login_required
def conversation_messages(conversation_id):
    if not _participant(conversation_id):
        return jsonify({"error": "Conversation not found."}), 404
    limit = min(max(request.args.get("limit", 50, type=int), 1), 100)
    before = request.args.get("before", type=int)
    query = Message.query.filter_by(conversation_id=conversation_id)
    if before:
        query = query.filter(Message.id < before)
    messages = query.order_by(desc(Message.id)).limit(limit).all()
    messages.reverse()
    return jsonify({"messages": [{
        "id": message.id, "sender_id": message.sender_id, "text": message.text,
        "created_at": _iso(message.created_at), "read_at": _iso(message.read_at),
    } for message in messages], "has_more": bool(before and len(messages) == limit)})


@main_bp.route("/api/conversations/<int:conversation_id>/messages", methods=["POST"])
@login_required
def conversation_send(conversation_id):
    if not _participant(conversation_id):
        return jsonify({"error": "Conversation not found."}), 404
    payload = request.get_json(silent=True) or request.form
    text = (payload.get("text") or "").strip()
    if not text or len(text) > 2200:
        return jsonify({"error": "Message must be between 1 and 2200 characters."}), 400
    conversation = db.session.get(Conversation, conversation_id)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    message = Message(conversation_id=conversation_id, sender_id=current_user.id, text=text, created_at=now)
    conversation.updated_at = now
    db.session.add(message)
    db.session.commit()
    return jsonify({"id": message.id, "sender_id": message.sender_id, "text": message.text, "created_at": _iso(message.created_at)}), 201


@main_bp.route("/api/conversations/<int:conversation_id>/read", methods=["POST"])
@login_required
def conversation_read(conversation_id):
    if not _participant(conversation_id):
        return jsonify({"error": "Conversation not found."}), 404
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    Message.query.filter_by(conversation_id=conversation_id).filter(Message.sender_id != current_user.id, Message.read_at.is_(None)).update({Message.read_at: now}, synchronize_session=False)
    db.session.commit()
    return jsonify({"read": True})


@main_bp.route("/notifications")
@login_required
def notifications_page():
    return render_template("main/notifications.html")


def _notification_data(notification):
    links = {
        "post_like": url_for("main.post_detail", post_id=notification.related_object_id) if notification.related_object_id else None,
        "post_comment": url_for("main.post_detail", post_id=notification.related_object_id) if notification.related_object_id else None,
        "follow": url_for("main.profile_view", username=notification.actor.username),
    }
    return {
        "id": notification.id, "type": notification.type, "created_at": _iso(notification.created_at),
        "read": notification.read_at is not None,
        "actor": {"id": notification.actor.id, "username": notification.actor.username, "profile_picture": notification.actor.profile_picture},
        "link": links.get(notification.type),
    }


@main_bp.route("/api/notifications")
@login_required
def notifications_list():
    notifications = Notification.query.filter_by(recipient_id=current_user.id).order_by(desc(Notification.created_at)).limit(100).all()
    unread = Notification.query.filter_by(recipient_id=current_user.id, read_at=None).count()
    return jsonify({"notifications": [_notification_data(n) for n in notifications], "unread": unread})


@main_bp.route("/api/notifications/<int:notification_id>/read", methods=["POST"])
@login_required
def notification_read(notification_id):
    notification = db.session.get(Notification, notification_id)
    if not notification:
        return jsonify({"error": "Notification not found."}), 404
    if notification.recipient_id != current_user.id:
        return jsonify({"error": "Forbidden."}), 403
    if not notification.read_at:
        notification.read_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.session.commit()
    return jsonify({"read": True})


@main_bp.route("/api/notifications/read-all", methods=["POST"])
@login_required
def notifications_read_all():
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    Notification.query.filter_by(recipient_id=current_user.id).filter(Notification.read_at.is_(None)).update({Notification.read_at: now}, synchronize_session=False)
    db.session.commit()
    return jsonify({"read": True})
