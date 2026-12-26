const flashes = document.querySelectorAll(".flash");
flashes.forEach((flash) => {
  window.setTimeout(() => flash.classList.add("fade-out"), 3500);
});

const desktopMoreButton = document.querySelector(".desktop-sidebar .sidebar-more");
const desktopMoreMenu = document.querySelector("#desktop-more-menu");
if (desktopMoreButton && desktopMoreMenu) {
  desktopMoreButton.addEventListener("click", () => {
    const willOpen = desktopMoreMenu.hidden;
    desktopMoreMenu.hidden = !willOpen;
    desktopMoreButton.setAttribute("aria-expanded", String(willOpen));
  });
  document.addEventListener("click", (event) => {
    if (!event.target.closest(".sidebar-more-wrap")) {
      desktopMoreMenu.hidden = true;
      desktopMoreButton.setAttribute("aria-expanded", "false");
    }
  });
}

document.querySelectorAll(".auth-card form").forEach((form) => {
  form.addEventListener("submit", () => {
    const submit = form.querySelector('input[type="submit"], button[type="submit"]');
    if (!submit || submit.disabled) return;
    submit.disabled = true;
    submit.value = submit.dataset.loading || "Please wait…";
  });
});

const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;

document.querySelectorAll(".post-save").forEach((button) => {
  button.addEventListener("click", async () => {
    const card = button.closest(".post-card");
    const saved = button.dataset.saved === "true";
    const response = await fetch(`/api/posts/${card.dataset.postId}/save`, {
      method: saved ? "DELETE" : "POST",
      headers: { "X-CSRFToken": csrfToken || "" },
    });
    if (!response.ok) return;
    const data = await response.json();
    button.dataset.saved = String(data.saved);
    button.textContent = data.saved ? "◆" : "♡";
  });
});

document.querySelectorAll(".post-share").forEach((button) => {
  button.addEventListener("click", async () => {
    const url = `${window.location.origin}/posts/${button.dataset.postId}`;
    if (navigator.share) {
      try { await navigator.share({ title: "Instagram post", url }); return; } catch (_) {}
    }
    try { await navigator.clipboard.writeText(url); }
    catch (_) { window.prompt("Copy post link", url); }
  });
});

document.querySelectorAll(".profile-message-button").forEach((button) => {
  button.addEventListener("click", async () => {
    const response = await fetch("/api/conversations", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken || "" },
      body: JSON.stringify({ user_id: Number(button.dataset.userId) }),
    });
    if (!response.ok) return;
    const data = await response.json();
    window.location.assign(`/direct?conversation=${data.conversation.id}`);
  });
});

const conversationList = document.querySelector("#conversation-list");
if (conversationList) {
  let activeConversation = null;
  let pollTimer = null;
  const escapeText = (value) => document.createElement("div").appendChild(document.createTextNode(value || "")).parentNode.innerHTML;
  document.querySelector("#dm-search")?.addEventListener("input", (event) => {
    const query = event.currentTarget.value.trim().toLowerCase();
    conversationList.querySelectorAll(".conversation-row").forEach((row) => {
      row.hidden = Boolean(query) && !row.textContent.toLowerCase().includes(query);
    });
  });
  const loadConversations = async () => {
    const response = await fetch("/api/conversations");
    if (!response.ok) { conversationList.innerHTML = "<p>Could not load conversations.</p>"; return; }
    const data = await response.json();
    if (!data.conversations.length) { conversationList.innerHTML = '<p class="empty-thread">No conversations yet.</p>'; return; }
    conversationList.innerHTML = data.conversations.map((conversation) => `
      <button class="conversation-row" data-id="${conversation.id}" type="button">
        ${conversation.participant?.profile_picture ? `<img src="/uploads/${encodeURIComponent(conversation.participant.profile_picture)}" alt="">` : '<span class="mini-avatar">?</span>'}
        <span><strong>${escapeText(conversation.participant?.username)}</strong><small>${escapeText(conversation.last_message || "No messages yet")}</small></span>
        ${conversation.unread ? `<b class="unread-dot">${conversation.unread}</b>` : ""}
      </button>`).join("");
  };
  const loadMessages = async (conversationId) => {
    const response = await fetch(`/api/conversations/${conversationId}/messages?limit=50`);
    if (!response.ok) return;
    const data = await response.json();
    const view = document.querySelector("#conversation-view");
    const participant = [...conversationList.querySelectorAll(".conversation-row")].find((row) => row.dataset.id === String(conversationId));
    view.innerHTML = `
      <header class="dm-chat-header"><button class="dm-back" type="button">←</button><strong>${escapeText(participant?.querySelector("strong")?.textContent || "Conversation")}</strong></header>
      <div class="dm-message-list">${data.messages.map((message) => `<div class="dm-message ${message.sender_id === current_user_id() ? "own" : ""}">${escapeText(message.text)}</div>`).join("")}</div>
      <form class="dm-composer"><input name="text" maxlength="2200" placeholder="Message…" required><button type="submit">Send</button></form>`;
    view.querySelector(".dm-message-list").scrollTop = view.scrollHeight;
    view.querySelector(".dm-back").addEventListener("click", () => document.querySelector(".dm-layout").classList.remove("chat-open"));
    view.querySelector("form").addEventListener("submit", async (event) => {
      event.preventDefault();
      const input = event.currentTarget.querySelector("input");
      await fetch(`/api/conversations/${conversationId}/messages`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken || "" },
        body: JSON.stringify({ text: input.value }),
      });
      input.value = "";
      loadMessages(conversationId);
      loadConversations();
    });
    await fetch(`/api/conversations/${conversationId}/read`, { method: "POST", headers: { "X-CSRFToken": csrfToken || "" } });
  };
  function current_user_id() {
    return Number(document.querySelector("#current-user-id")?.value || 0);
  }
  conversationList.addEventListener("click", (event) => {
    const row = event.target.closest(".conversation-row");
    if (!row) return;
    activeConversation = Number(row.dataset.id);
    document.querySelector(".dm-layout").classList.add("chat-open");
    loadMessages(activeConversation);
  });
  loadConversations();
  pollTimer = window.setInterval(() => {
    loadConversations();
    if (activeConversation) loadMessages(activeConversation);
  }, 5000);
  const requested = new URLSearchParams(window.location.search).get("conversation");
  if (requested) window.setTimeout(() => {
    activeConversation = Number(requested);
    document.querySelector(".dm-layout").classList.add("chat-open");
    loadMessages(activeConversation);
  }, 200);
}

const notificationsList = document.querySelector("#notifications-list");
if (notificationsList) {
  const loadNotifications = async () => {
    const response = await fetch("/api/notifications");
    if (!response.ok) { notificationsList.innerHTML = "<p>Could not load notifications.</p>"; return; }
    const data = await response.json();
    if (!data.notifications.length) { notificationsList.innerHTML = '<p class="notifications-empty">You’re all caught up.</p>'; return; }
    notificationsList.innerHTML = data.notifications.map((notification) => `
      <article class="notification-row ${notification.read ? "" : "unread"}" data-id="${notification.id}">
        ${notification.actor.profile_picture ? `<img src="/uploads/${encodeURIComponent(notification.actor.profile_picture)}" alt="">` : '<span class="mini-avatar">?</span>'}
        <div><a href="/profile/${encodeURIComponent(notification.actor.username)}"><strong>${notification.actor.username}</strong></a> ${notification.type === "follow" ? "started following you." : notification.type === "post_like" ? "liked your post." : "commented on your post."}<small>${notification.created_at || ""}</small></div>
        ${notification.type === "follow" ? `<button class="notification-follow-back" type="button" data-user-id="${notification.actor.id}">Follow back</button>` : notification.link ? `<a href="${notification.link}" class="notification-link">View</a>` : ""}
      </article>`).join("");
    notificationsList.querySelectorAll(".notification-follow-back").forEach((button) => button.addEventListener("click", async (event) => {
      event.stopPropagation();
      const response = await fetch(`/api/users/${button.dataset.userId}/follow`, {
        method: "POST",
        headers: { "X-CSRFToken": csrfToken || "" },
      });
      if (!response.ok) return;
      button.textContent = "Following";
      button.disabled = true;
    }));
    notificationsList.querySelectorAll(".notification-row").forEach((row) => row.addEventListener("click", async () => {
      await fetch(`/api/notifications/${row.dataset.id}/read`, { method: "POST", headers: { "X-CSRFToken": csrfToken || "" } });
      row.classList.remove("unread");
    }));
  };
  document.querySelector("#notifications-read-all")?.addEventListener("click", async () => {
    await fetch("/api/notifications/read-all", { method: "POST", headers: { "X-CSRFToken": csrfToken || "" } });
    loadNotifications();
  });
  loadNotifications();
}

const reelFeed = document.querySelector(".reels-feed");
if (reelFeed) {
  const reelItems = [...reelFeed.querySelectorAll(".reel-item")];
  const playReel = (item) => item.querySelector("video")?.play().catch(() => {});
  const pauseReel = (item) => {
    const video = item?.querySelector("video");
    if (video) video.pause();
  };
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      const item = entry.target;
      if (entry.isIntersecting && entry.intersectionRatio >= 0.72) playReel(item);
      else pauseReel(item);
    });
  }, { threshold: [0.72] });
  reelItems.forEach((item) => observer.observe(item));

  reelItems.forEach((item) => {
    const video = item.querySelector(".reel-video");
    item.querySelector(".reel-mute")?.addEventListener("click", (event) => {
      video.muted = !video.muted;
      event.currentTarget.classList.toggle("is-muted", video.muted);
      event.currentTarget.setAttribute("aria-label", video.muted ? "Unmute reel" : "Mute reel");
    });
    item.querySelector(".reel-play")?.addEventListener("click", (event) => {
      if (video.paused) {
        video.play().catch(() => {});
        event.currentTarget.classList.remove("is-paused");
      } else {
        video.pause();
        event.currentTarget.classList.add("is-paused");
      }
    });
    video.addEventListener("click", () => video.paused ? video.play().catch(() => {}) : video.pause());
    item.querySelector(".reel-like")?.addEventListener("click", async (event) => {
      const button = event.currentTarget;
      const liked = button.dataset.liked === "true";
      const response = await fetch(`/api/reels/${item.dataset.reelId}/like`, {
        method: liked ? "DELETE" : "POST",
        headers: { "X-CSRFToken": csrfToken || "" },
      });
      if (!response.ok) return;
      const data = await response.json();
      button.dataset.liked = String(data.liked);
      button.classList.toggle("is-liked", data.liked);
      button.querySelector(".reel-like-count").textContent = data.count;
    });
    item.querySelector(".reel-share")?.addEventListener("click", async () => {
      const response = await fetch(`/reels/share/${item.dataset.reelId}`);
      if (!response.ok) return;
      const data = await response.json();
      const shareData = { title: "Reel", url: data.url };
      if (navigator.share) {
        try { await navigator.share(shareData); return; } catch (_) {}
      }
      try { await navigator.clipboard.writeText(data.url); } catch (_) {
        window.prompt("Copy reel link", data.url);
      }
    });
    item.querySelector(".reel-delete")?.addEventListener("click", async () => {
      if (!window.confirm("Delete this reel?")) return;
      const response = await fetch(`/api/reels/${item.dataset.reelId}`, {
        method: "DELETE",
        headers: { "X-CSRFToken": csrfToken || "" },
      });
      if (response.ok) item.remove();
    });
  });
  document.addEventListener("keydown", (event) => {
    const visible = reelItems.find((item) => {
      const rect = item.getBoundingClientRect();
      return rect.top >= -rect.height * 0.3 && rect.top < window.innerHeight * 0.7;
    });
    if (!visible) return;
    if (event.key === " ") {
      event.preventDefault();
      visible.querySelector(".reel-play")?.click();
    } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const index = reelItems.indexOf(visible);
      reelItems[Math.max(0, Math.min(reelItems.length - 1, index + (event.key === "ArrowDown" ? 1 : -1)))]?.scrollIntoView({ behavior: "smooth" });
    }
  });
}

const reelUploadPanel = document.querySelector("#reel-upload-panel");
document.querySelector("#open-reel-upload")?.addEventListener("click", () => { reelUploadPanel.hidden = false; });
document.querySelector("#close-reel-upload")?.addEventListener("click", () => { reelUploadPanel.hidden = true; });
const reelVideoInput = document.querySelector("#reel-video");
reelVideoInput?.addEventListener("change", () => {
  const file = reelVideoInput.files?.[0];
  if (!file) return;
  const preview = document.querySelector("#reel-preview");
  preview.src = URL.createObjectURL(file);
  preview.hidden = false;
  preview.addEventListener("loadedmetadata", () => {
    document.querySelector("#reel-duration").value = String(preview.duration || "");
  }, { once: true });
});
document.querySelector("#reel-upload-form")?.addEventListener("submit", (event) => {
  event.preventEvent?.("submit");
  event.preventDefault();
  const form = event.currentTarget;
  const submit = form.querySelector('button[type="submit"]');
  const status = document.querySelector("#reel-upload-status");
  submit.disabled = true;
  submit.textContent = "Uploading…";
  status.textContent = "Uploading…";
  const xhr = new XMLHttpRequest();
  xhr.open("POST", form.action);
  xhr.setRequestHeader("X-CSRFToken", csrfToken || "");
  xhr.upload.addEventListener("progress", (progress) => {
    if (progress.lengthComputable) status.textContent = `Uploading… ${Math.round(progress.loaded / progress.total * 100)}%`;
  });
  xhr.onload = () => {
    submit.disabled = false;
    submit.textContent = "Upload reel";
    if (xhr.status >= 200 && xhr.status < 300) {
      status.textContent = "Upload complete.";
      window.location.reload();
    } else {
      try { status.textContent = JSON.parse(xhr.responseText).error || "Upload failed."; }
      catch (_) { status.textContent = "Upload failed."; }
    }
  };
  xhr.onerror = () => { submit.disabled = false; submit.textContent = "Upload reel"; status.textContent = "Upload failed."; };
  xhr.send(new FormData(form));
});

document.querySelectorAll(".profile-follow-button").forEach((button) => {
  button.addEventListener("click", async () => {
    const following = button.dataset.following === "true";
    const response = await fetch(`/api/users/${button.dataset.userId}/follow`, {
      method: following ? "DELETE" : "POST",
      headers: { "X-CSRFToken": csrfToken || "" },
    });
    if (!response.ok) return;
    const data = await response.json();
    button.dataset.following = String(data.following);
    button.textContent = data.following ? "Following" : "Follow";
    const count = document.querySelector(".follower-count");
    if (count) count.textContent = data.followers;
  });
});

const exploreQuery = document.querySelector("#explore-query");
if (exploreQuery) {
  const results = document.querySelector("#search-results");
  let timer;
  let controller;
  const render = (data) => {
    results.hidden = false;
    const users = data.users || [];
    const posts = data.posts || [];
    if (!users.length && !posts.length) {
      results.innerHTML = "<p>No results found.</p>";
      return;
    }
    const userHtml = users.map((user) => {
      const picture = user.profile_picture
        ? `<img src="/uploads/${encodeURIComponent(user.profile_picture)}" alt="">`
        : `<span class="mini-avatar">${(user.username[0] || "?").toUpper()}</span>`;
      return `<a class="search-user" href="/profile/${encodeURIComponent(user.username)}">${picture}<span><strong>${escapeHtml(user.username)}</strong><small>${escapeHtml(user.display_name)}</small></span></a>`;
    }).join("");
    const postHtml = posts.map((post) =>
      `<a class="search-post" href="/posts/${post.id}"><strong>${escapeHtml(post.username)}</strong><span>${escapeHtml(post.caption)}</span></a>`
    ).join("");
    results.innerHTML = `<div>${userHtml}</div>${postHtml ? `<div class="search-posts">${postHtml}</div>` : ""}`;
  };
  const escapeHtml = (value) => document.createElement("div").appendChild(document.createTextNode(value || "")).parentNode.innerHTML;
  exploreQuery.addEventListener("input", () => {
    window.clearTimeout(timer);
    controller?.abort();
    const query = exploreQuery.value.trim();
    if (!query) {
      results.hidden = true;
      results.innerHTML = "";
      return;
    }
    results.hidden = false;
    results.innerHTML = "<p>Searching…</p>";
    timer = window.setTimeout(async () => {
      controller = new AbortController();
      const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`, { signal: controller.signal });
      if (!response.ok) return;
      render(await response.json());
    }, 300);
  });
}

document.querySelectorAll("#post-image").forEach((input) => {
  input.addEventListener("change", () => {
    const file = input.files?.[0];
    if (!file) return;
    const preview = document.querySelector("#post-preview");
    const placeholder = document.querySelector("#post-preview-placeholder");
    preview.src = URL.createObjectURL(file);
    preview.hidden = false;
    if (placeholder) placeholder.hidden = true;
  });
});

document.querySelector("#post-file-trigger")?.addEventListener("click", () => {
  document.querySelector("#post-image")?.click();
});

document.querySelector("#post-caption")?.addEventListener("input", (event) => {
  const count = document.querySelector("#post-caption-count");
  if (count) count.textContent = String(event.currentTarget.value.length);
});

document.querySelectorAll("#post-create-form").forEach((form) => {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    submit.textContent = "Sharing…";
    const response = await fetch(form.action || window.location.pathname, {
      method: "POST",
      body: new FormData(form),
      headers: { "X-CSRFToken": csrfToken || "" },
    });
    if (response.ok) {
      window.location.assign("/");
      return;
    }
    const html = await response.text();
    const page = new DOMParser().parseFromString(html, "text/html");
    const error = page.querySelector(".form-error")?.textContent;
    alert(error || "The post could not be created.");
    submit.disabled = false;
    submit.textContent = "Share";
  });
});

document.querySelectorAll(".like-button").forEach((button) => {
  button.addEventListener("click", async () => {
    const card = button.closest(".post-card");
    const response = await fetch(`/api/posts/${card.dataset.postId}/like`, {
      method: "POST",
      headers: { "X-CSRFToken": csrfToken || "" },
    });
    if (!response.ok) return;
    const data = await response.json();
    button.dataset.liked = String(data.liked);
    button.textContent = data.liked ? "♥" : "♡";
    card.querySelector(".like-count").textContent = data.count;
  });
});

document.querySelectorAll(".comment-focus").forEach((button) => {
  button.addEventListener("click", () => button.closest(".post-card").querySelector(".comment-form input").focus());
});

document.querySelectorAll(".comment-form").forEach((form) => {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const card = form.closest(".post-card");
    const input = form.querySelector("input");
    const response = await fetch(`/api/posts/${card.dataset.postId}/comments`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken || "" },
      body: JSON.stringify({ text: input.value }),
    });
    if (!response.ok) {
      alert("The comment could not be added.");
      return;
    }
    const data = await response.json();
    const paragraph = document.createElement("p");
    paragraph.dataset.commentId = data.id;
    paragraph.innerHTML = `<strong>${data.author}</strong> ${data.text}`;
    card.querySelector(".comment-list").appendChild(paragraph);
    card.querySelector(".comment-count").textContent = data.count;
    input.value = "";
  });
});

document.querySelectorAll(".delete-comment").forEach((button) => {
  button.addEventListener("click", async () => {
    const comment = button.closest("[data-comment-id]");
    const card = comment.closest(".post-card");
    const response = await fetch(`/api/comments/${comment.dataset.commentId}`, {
      method: "DELETE",
      headers: { "X-CSRFToken": csrfToken || "" },
    });
    if (!response.ok) return;
    const data = await response.json();
    comment.remove();
    card.querySelector(".comment-count").textContent = data.count;
  });
});

document.querySelectorAll("#story-media").forEach((input) => {
  input.addEventListener("change", () => {
    const file = input.files?.[0];
    if (!file) return;
    const url = URL.createObjectURL(file);
    const image = document.querySelector("#story-preview");
    const video = document.querySelector("#story-video-preview");
    const placeholder = document.querySelector("#story-preview-placeholder");
    if (placeholder) placeholder.hidden = true;
    if (file.type.startsWith("video/")) {
      image.hidden = true;
      video.hidden = false;
      video.src = url;
    } else {
      video.hidden = true;
      video.pause();
      image.hidden = false;
      image.src = url;
    }
  });
});

document.querySelectorAll("#story-create-form").forEach((form) => {
  form.addEventListener("submit", async (event) => {
    event.preventEvent?.("submit");
    event.preventDefault();
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    submit.textContent = "Sharing…";
    const response = await fetch(form.action || window.location.pathname, {
      method: "POST",
      body: new FormData(form),
      headers: { "X-CSRFToken": csrfToken || "" },
    });
    if (response.ok) {
      window.location.assign("/");
      return;
    }
    const page = new DOMParser().parseFromString(await response.text(), "text/html");
    alert(page.querySelector(".form-error")?.textContent || "The story could not be created.");
    submit.disabled = false;
    submit.textContent = "Share story";
  });
});

const viewer = document.querySelector(".story-viewer");
if (viewer) {
  const slides = [...viewer.querySelectorAll(".story-slide")];
  const bars = [...viewer.querySelectorAll(".story-progress i")];
  let index = 0;
  let timer;
  let paused = false;

  const clearTimer = () => window.clearTimeout(timer);
  const markSeen = async (slide) => {
    await fetch(`/api/stories/${slide.dataset.storyId}/seen`, {
      method: "POST",
      headers: { "X-CSRFToken": csrfToken || "" },
    }).catch(() => {});
  };

  const schedule = (slide) => {
    clearTimer();
    if (paused) return;
    const video = slide.querySelector("video");
    const duration = slide.dataset.mediaType === "video" && video?.duration ? video.duration * 1000 : 5000;
    bars[index].style.animation = "none";
    void bars[index].offsetWidth;
    bars[index].style.animation = `storyProgress ${duration}ms linear forwards`;
    timer = window.setTimeout(() => show(index + 1), duration);
  };

  const show = (nextIndex) => {
    if (nextIndex >= slides.length) {
      window.location.assign("/");
      return;
    }
    if (nextIndex < 0) nextIndex = 0;
    slides[index]?.querySelector("video")?.pause();
    slides[index].hidden = true;
    slides[index].classList.remove("active");
    bars[index].style.animation = "";
    index = nextIndex;
    slides[index].hidden = false;
    slides[index].classList.add("active");
    const slide = slides[index];
    markSeen(slide);
    const video = slide.querySelector("video");
    if (video) {
      video.currentTime = 0;
      video.play().catch(() => {});
    }
    schedule(slide);
  };

  markSeen(slides[0]);
  schedule(slides[0]);
  viewer.querySelector(".story-prev").addEventListener("click", () => show(index - 1));
  viewer.querySelector(".story-next").addEventListener("click", () => show(index + 1));
  viewer.addEventListener("keydown", (event) => {
    if (event.key === "ArrowLeft") show(index - 1);
    if (event.key === "ArrowRight") show(index + 1);
    if (event.key === "Escape") window.location.assign("/");
  });
  const pause = () => { paused = true; clearTimer(); slides[index].querySelector("video")?.pause(); bars[index].style.animationPlayState = "paused"; };
  const resume = () => { paused = false; const video = slides[index].querySelector("video"); if (video?.paused) video.play().catch(() => {}); schedule(slides[index]); };
  viewer.addEventListener("pointerdown", (event) => { if (!event.target.closest("a, button")) pause(); });
  viewer.addEventListener("pointerup", resume);
  viewer.addEventListener("pointercancel", resume);

  viewer.querySelector(".story-delete")?.addEventListener("click", async (event) => {
    event.stopPropagation();
    const slide = slides[index];
    const response = await fetch(`/api/stories/${slide.dataset.storyId}`, {
      method: "DELETE",
      headers: { "X-CSRFToken": csrfToken || "" },
    });
    if (response.ok) {
      window.location.assign("/");
    }
  });
  viewer.focus();
}
