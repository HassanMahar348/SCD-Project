from pathlib import Path
import sqlite3
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.platypus import Image as RLImage

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Project_Report"
OUT.mkdir(exist_ok=True)

SESSION_DB = Path(r"C:\Users\DELL\.copilot\session-store.db")
PROJECT_SESSION_IDS = [
    "d1a78405-0af7-4562-a0d3-832a13da04e9",
    "843322af-fd18-44ee-abb9-f357473be413",
    "31468576-ffb2-4e85-883f-0fef4a71fb7d",
    "8904d65f-8bd5-49dc-ae36-3d18722f8b89",
    "a4cdf669-f7ba-4c0e-b626-6da325de9add",
    "2ece5ebb-89cf-48cf-abfd-97bf656411cd",
]

def load_project_prompts():
    if not SESSION_DB.exists():
        return []
    con = sqlite3.connect(SESSION_DB)
    placeholders = ",".join("?" for _ in PROJECT_SESSION_IDS)
    rows = con.execute(
        f"SELECT session_id, turn_index, COALESCE(user_message,''), timestamp FROM turns "
        f"WHERE session_id IN ({placeholders}) ORDER BY timestamp, turn_index",
        PROJECT_SESSION_IDS,
    ).fetchall()
    con.close()
    return [{"session_id": r[0], "turn_index": r[1], "prompt": r[2], "timestamp": r[3]} for r in rows]

PROJECT_PROMPTS = load_project_prompts()

def prompt_documentation(item, number):
    p = item["prompt"]
    low = p.lower()
    if "Pasted text #1" in p:
        return ("Unavailable pasted/attachment prompt", "Underlying pasted text unavailable", "None recoverable", "Unavailable")
    if "fresh development" in low:
        return ("Initial project foundation", "Create the Flask Instagram-inspired foundation and mobile-first scope.", "app/, templates/static, requirements/configuration", "Implemented to initial/future-phase baseline; later phases expanded")
    if "phase 2" in low or "authentication fixes" in low or "registration and login" in low:
        return ("Authentication", "Implement/fix registration, login, logout and protected flows.", "app/auth/, app/models.py", "Implemented; isolated authentication tests reported")
    if "phase 3" in low or "feed and post" in low:
        return ("Feed/posts", "Implement feed, post creation/upload/detail and interactions.", "app/main/routes.py, app/models.py, post templates", "Source present; tests reported")
    if "phase 4" in low or "stories system" in low:
        return ("Stories", "Implement story create/view/seen/delete behavior.", "app/main/routes.py, story templates", "Implemented; story tests reported")
    if "phase 5" in low or "explore" in low:
        return ("Explore/profiles/follows", "Implement explore/search/profile/follow features.", "app/main/routes.py, explore/profile/follow templates", "Implemented; phase tests reported")
    if "phase 6" in low or "reels" in low:
        return ("Reels", "Implement reel upload/feed/media/interactions.", "app/main/routes.py, reels template/static", "Implemented; browser codec not visually verified")
    if "phase 7" in low or "direct messages" in low:
        return ("DM/notifications", "Implement conversations, polling, read state and notifications.", "app/main/routes.py, messages/notifications templates", "Implemented; polling architecture")
    if "phase 8" in low or "final completion" in low:
        return ("Final completion/UI", "Complete saved/settings areas and UI polish.", "app/main/routes.py, settings/saved templates/static", "Source present; visual verification unavailable")
    if "phase 9" in low or "final application audit" in low:
        return ("Final QA/audit", "Audit, browser-test and document project.", "Project-wide/tests/docs", "Automated checks recorded; browser screenshots unavailable")
    if "migration" in low or "alembic" in low:
        return ("Migration setup/audit", "Inspect/setup/audit Flask-Migrate and Alembic.", "migrations/, config.py", "Historical migration work; database not modified in report task")
    if "http 500" in low or "login page" in low or "login form" in low:
        return ("Login 500 debugging", "Diagnose/fix login GET or POST failures.", "app/auth/routes.py, app/models.py, auth templates", "Outcome should be verified from later source/tests; do not infer more")
    if "database" in low and ("account" in low or "hassan" in low or "sqlite" in low):
        return ("Account/database investigation", "Locate prior account/database read-only.", "External/other project databases; no project file change intended", "Investigation-only; outcome not established by this report audit")
    if "sidebar" in low or "visual redesign" in low or "desktop instagram home" in low:
        return ("UI redesign/sidebar/home", "Redesign or adjust responsive UI against references.", "Templates and app/static/", "Source changes may exist; visual completion not screenshot-verified")
    if "profile_view" in low or "builderror" in low:
        return ("Profile route fix", "Correct profile endpoint URL-building.", "app/main/routes.py, templates calling profile_view", "Fix recorded in project status; browser verification unavailable")
    if "final qa engineer" in low or "project report" in low or "final project report" in low:
        return ("QA/report preparation", "Audit final project and prepare documentation.", "Tests/docs/project report", "Report/task output; automated checks referenced")
    return ("Project support/follow-up", "Recoverable user-requested project work or follow-up.", "Files not uniquely determined from prompt/source audit", "Status not independently established")


INITIAL_PROMPT = """# PROJECT: INSTAGRAM CLONE — FRESH DEVELOPMENT
You are a senior full-stack engineer, mobile-first UI/UX designer, Flask developer, and software architect.

Build a professional Instagram Clone from scratch. The primary goal is to recreate the visual experience, navigation patterns, and interactions of the actual Instagram MOBILE APPLICATION while ensuring that the application works perfectly in mobile and desktop browsers.

This project is for a university Software Construction and Development assignment.

# 1. CRITICAL PROJECT REQUIREMENTS

1. Start with a completely fresh implementation.
2. Ignore the previous Instagram Clone implementation entirely.
3. Do not reuse or depend on previous project code.
4. Use Instagram branding and familiar Instagram terminology.
5. Do not use the invented name Lumora anywhere in the user interface.
6. The primary design target is the actual Instagram mobile application experience.
7. Desktop browser support is mandatory.
8. Build real functional features, not just static mockup screens.
9. Do not create fake buttons or misleading interactions.
10. Preserve unrelated files and never overwrite them.
11. Never delete, reset, migrate, or modify an existing database without explicit approval.
12. Work autonomously: inspect, plan, implement, test, and report.

# 2. PROJECT TYPE
Build a MOBILE-FIRST RESPONSIVE INSTAGRAM EXPERIENCE.

This is a browser-based application with a mobile-app-style interface.

IMPORTANT:

- Do not build a traditional desktop-first website.
- Do not build a native Android-only application.
- Do not use a WebView wrapper.
- Do not make the mobile interface look like a compressed desktop website.
The mobile experience must be the primary design reference.

# 3. TECHNOLOGY STACK
Backend:

- Python
- Flask
- Flask Blueprints
- Flask-Login
- Flask-WTF and CSRF protection
- SQLAlchemy
- Werkzeug password hashing
Frontend:

- HTML5
- CSS3
- Vanilla JavaScript
- Fetch API
- Responsive Flexbox and CSS Grid
Database:

- PostgreSQL
- Environment-based database configuration
Other:

- Pillow for image processing
- Secure file uploads
- Environment variables for secrets and configuration

# 4. INSTAGRAM MOBILE UI DESIGN
Recreate the familiar Instagram mobile interface.

Mobile requirements:

- Instagram-style top navigation and logo.
- Stories displayed as circular profile images.
- Horizontally scrollable stories.
- Feed with Instagram-style post cards.
- Profile pictures and usernames.
- Post images and videos.
- Like, comment, share and save interactions.
- Bottom navigation with Home, Explore, Create, Reels and Profile.
- Full-screen vertical Reels viewing experience.
- Instagram-style profile page.
- Mobile-friendly messaging interface.
- Touch-friendly controls and appropriate spacing.
- Smooth scrolling and polished transitions.
- Responsive modals and menus.

# 5. DESKTOP RESPONSIVE DESIGN
The same application must work properly in desktop browsers.

Desktop requirements:

- Responsive left sidebar navigation.
- Centered home feed.
- Appropriate content width.
- Responsive profile grid.
- Desktop messaging layout.
- Properly adapted Explore and Reels pages.
- No unnecessary horizontal scrolling.
- Consistent Instagram visual identity.
- Proper keyboard and mouse interaction.
Responsive breakpoints must cover:

- Small phones: 320px and above.
- Standard smartphones.
- Tablets.
- Laptops.
- Large desktop screens.

# 6. INITIAL PROJECT IMPLEMENTATION
Create a clean project structure with:

1. Flask application factory.
2. Configuration management.
3. SQLAlchemy database integration.
4. Authentication blueprint.
5. Main blueprint.
6. Reusable template components.
7. Static CSS and JavaScript structure.
8. Responsive application shell.
9. Login page.
10. Registration page.
11. Home feed page.
12. Explore page.
13. Reels page.
14. Messages page.
15. Profile page.
16. Responsive navigation.
17. Reusable design tokens.
18. README documentation.
19. requirements.txt.
20. .env.example.
21. Initial automated tests.

# 7. AUTHENTICATION FOUNDATION
Prepare the authentication architecture:

- User registration.
- User login.
- Secure password hashing.
- Username and email validation.
- Logout.
- Login-required page protection.
- CSRF protection.
- Secure session configuration.
- Useful validation and error messages.
Implement the actual authentication functionality if it fits cleanly into this initial phase.

# 8. DESIGN QUALITY
The interface should look polished and professional.

Use:

- Instagram-inspired typography.
- Consistent iconography.
- Proper spacing and alignment.
- Subtle borders and hover effects.
- Consistent colors.
- Responsive image containers.
- Appropriate loading and empty states.
Avoid:

- Generic admin-dashboard designs.
- Excessive gradients.
- Random colors.
- Oversized headings.
- Unnecessary cards.
- Fake functionality.
- Placeholder content presented as real user data.

# 9. SECURITY AND CODE QUALITY

- Never hardcode secret keys.
- Never store plaintext passwords.
- Validate uploaded files.
- Prevent unsafe file paths.
- Use CSRF protection.
- Validate and sanitize user inputs.
- Handle errors properly.
- Keep backend and frontend code modular.
- Avoid unnecessary dependencies.
- Never expose sensitive configuration.

# 10. EXECUTION INSTRUCTIONS
First inspect the current VS Code workspace.

Create the new project inside a separate directory named:

instagram_clone_new

Do not modify or delete the old project.

Before implementation:

- Check the available Python version.
- Check the available PostgreSQL setup.
- Identify existing workspace files.
- Avoid destructive commands.
- Do not connect to or modify any existing database.
Then implement the initial foundation.

Do not stop after writing a plan.

Actually:

1. Create project files.
2. Implement the Flask foundation.
3. Create responsive mobile-first templates.
4. Implement responsive desktop adaptations.
5. Create authentication foundation.
6. Configure dependencies.
7. Add documentation.
8. Add initial tests.
9. Run available checks.
10. Fix errors where possible.
If PostgreSQL is not available, create safe configuration instructions and do not silently substitute or modify another database.

# 11. TESTING
Verify:

- Flask application starts.
- Templates render.
- Navigation routes work.
- Login and registration pages render.
- Responsive layouts are implemented.
- No broken internal links.
- No missing static assets.
- No obvious JavaScript errors.
- Initial tests pass.
Do not claim something is tested unless you actually run the test.

# 12. FINAL REPORT
When finished, provide:

1. Project folder structure.
2. Files created.
3. Features implemented.
4. Technology configuration.
5. Commands executed.
6. Tests executed and actual results.
7. Remaining issues.
8. Exact instructions for running the application.
IMPORTANT: Complete the initial foundation before moving to the next development phase. Do not attempt to implement every Instagram feature in this first phase. Keep the architecture ready for future phases without generating unnecessary unfinished code."""

PHASES = [
    ("Phase 2 — Complete Instagram Authentication",
     "# PHASE 2 — COMPLETE INSTAGRAM AUTHENTICATION\nContinue working in the existing fresh project `instagram_clone_new`.",
     "Authentication routes/forms/templates, password hashing and login-required protection.",
     "app/auth/routes.py, app/auth/forms.py, app/templates/auth/, app/models.py", "Implemented; covered by isolated tests."),
    ("Phase 3 — Complete Instagram Feed and Post System",
     "# PHASE 3 — COMPLETE INSTAGRAM FEED AND POST SYSTEM\nContinue development in the existing `instagram_clone_new` project.",
     "Feed, post creation/upload, post detail, likes, comments and save-related behavior.",
     "app/main/routes.py, app/models.py, app/templates/main/home.html, create.html, post_detail.html", "Implemented; source and isolated tests indicate present."),
    ("Phase 4 — Complete Instagram Stories System",
     "# PHASE 4 — COMPLETE INSTAGRAM STORIES SYSTEM\nContinue developing the existing `instagram_clone_new` project.",
     "Story creation/viewer, story media and seen/deletion behavior.",
     "app/main/routes.py, app/models.py, app/templates/main/story_create.html, story_viewer.html", "Implemented; covered by isolated story tests."),
    ("Phase 5 — Explore, Search, Profiles and Follow System",
     "# PHASE 5 — INSTAGRAM EXPLORE, SEARCH, PROFILES AND FOLLOW SYSTEM\nContinue working in the existing instagram_clone_new project.",
     "Explore/search, profile display/editing, follow/unfollow and follower/following lists.",
     "app/main/routes.py, explore/profile/follow_list templates", "Implemented; covered by Phase 5 tests."),
    ("Phase 6 — Complete Instagram Reels System",
     "# PHASE 6 — COMPLETE INSTAGRAM REELS SYSTEM\nContinue in the existing `instagram_clone_new` project.",
     "Reel upload/feed/media delivery, like/delete/share interactions.",
     "app/main/routes.py, app/models.py, app/templates/main/reels.html", "Implemented; playback varies by browser/codec."),
    ("Phase 7 — Direct Messages and Notifications",
     "# PHASE 7 — INSTAGRAM DIRECT MESSAGES (DM) + NOTIFICATIONS\nContinue development in the existing fresh Instagram Clone project:",
     "Conversations, polling messages/read state and follow/like/comment notifications.",
     "app/main/routes.py, app/templates/main/messages.html, notifications.html", "Implemented; DM is polling rather than real-time push."),
    ("Phase 8 — Final Completion and UI Polish",
     "# PHASE 8 — INSTAGRAM CLONE FINAL COMPLETION & UI POLISH\nProject:\nC:\\Users\\DELL\\Documents\\sem8\\scd\\labs\\InstaClone_new",
     "Saved posts, settings, account/profile updates and final UI/presentation polish.",
     "app/main/routes.py, settings/saved_posts templates and app/static/", "Implemented; final browser visual verification unavailable."),
    ("Phase 9 — Final Application Audit and Bug Fixes",
     "# PHASE 9 — FINAL APPLICATION AUDIT, BROWSER TESTING & BUG FIXES\nProject:\nC:\\Users\\DELL\\Documents\\sem8\\scd\\labs\\InstaClone_new",
     "Final audit, browser testing, bug fixes and documentation/status preparation.",
     "Project-wide", "Automated suite and JS syntax verified; browser/screenshots not verified."),
]

LATER_PROMPTS = [
    ("Master mobile/desktop UI redesign",
     "# MASTER PHASE — COMPLETE INSTAGRAM MOBILE APP UI REDESIGN\nPROJECT:\nC:\\Users\\DELL\\Documents\\sem8\\scd\\labs\\InstaClone_new",
     "Comprehensive redesign of all screens/components for mobile-first Instagram-inspired UI; desktop remains responsive.",
     "app/static/css/app.css, app/static/js/app.js and templates", "Implementation source present; visual browser verification unavailable."),
    ("Complete visual redesign",
     "You must perform a COMPLETE visual redesign of my existing Instagram Clone project.",
     "Visual redesign; supplied reference screenshots were mentioned, but are not present in accessible storage.",
     "Templates and static assets", "Status cannot be visually confirmed; source contains responsive redesign."),
]


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run()
    fld_char1 = OxmlElement('w:fldChar'); fld_char1.set(qn('w:fldCharType'), 'begin')
    instr_text = OxmlElement('w:instrText'); instr_text.set(qn('xml:space'), 'preserve'); instr_text.text = 'PAGE'
    fld_char2 = OxmlElement('w:fldChar'); fld_char2.set(qn('w:fldCharType'), 'end')
    run._r.append(fld_char1); run._r.append(instr_text); run._r.append(fld_char2)


def style_doc(doc):
    sec = doc.sections[0]
    sec.top_margin = Inches(0.7); sec.bottom_margin = Inches(0.7)
    sec.left_margin = Inches(0.8); sec.right_margin = Inches(0.8)
    styles = doc.styles
    styles['Normal'].font.name = 'Arial'; styles['Normal'].font.size = Pt(9)
    styles['Title'].font.name = 'Arial'; styles['Title'].font.size = Pt(26)
    for s in ('Heading 1','Heading 2','Heading 3'):
        styles[s].font.name = 'Arial'
    styles['Heading 1'].font.size = Pt(16)
    styles['Heading 2'].font.size = Pt(12)
    footer = sec.footer.paragraphs[0]
    add_page_number(footer)


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text); r.bold = True; r.font.size = Pt(8)


def add_code_box(doc, text):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.columns[0].width = Inches(6.7)
    cell = table.cell(0,0); cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
    for i, line in enumerate(text.splitlines()):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(line); r.font.name = 'Courier New'; r.font.size = Pt(7)
    shading = OxmlElement('w:shd'); shading.set(qn('w:fill'), 'F2F2F2'); cell._tc.get_or_add_tcPr().append(shading)


def build_docx():
    doc = Document()
    style_doc(doc)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run('Instagram Clone').bold = True
    p.runs[0].font.size = Pt(28)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('Project Development Report'); r.bold = True; r.font.size = Pt(20)
    doc.add_paragraph('\n')
    p = doc.add_paragraph('University Project Report'); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph('\n\nPrepared from verified workspace and accessible session records\n'); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()

    doc.add_heading('Project Introduction', level=1)
    doc.add_paragraph('This report documents the Instagram Clone developed in the `InstaClone_new` workspace: a Flask/SQLAlchemy social application with responsive templates and Vanilla JavaScript. The project includes authentication, feed/posts, stories, profiles/follows, Explore/search, Reels, direct messages, notifications, saved posts and settings.')

    doc.add_heading('Verified Screenshot Evidence', level=1)
    doc.add_paragraph('The following images are genuine browser captures from the running existing application. Protected application pages could not be captured without an authorized existing session and are not represented by substitute/login screenshots.')
    evidence = [
        ("01_login_desktop.png", "Figure 2. Login page — desktop (1366×768), genuine browser capture."),
        ("01_login_mobile.png", "Figure 3. Login page — mobile (390×844), genuine browser capture."),
        ("02_registration_desktop.png", "Figure 4. Registration page — desktop (1366×768), genuine browser capture."),
        ("02_registration_mobile.png", "Figure 5. Registration page — mobile (390×844), genuine browser capture."),
    ]
    screenshots_dir = OUT / "Screenshots"
    for filename, text in evidence:
        image_path = screenshots_dir / filename
        if image_path.exists():
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(str(image_path), width=Inches(3.2 if "_mobile" in filename else 6.35))
            caption(doc, text)
    invalid_evidence = [
        ("01_login_desktop_invalid_credentials.png", "Figure 6. Login validation — desktop (1366×768), genuine invalid-credential attempt."),
        ("01_login_mobile_invalid_credentials.png", "Figure 7. Login validation — mobile (390×844), genuine invalid-credential attempt."),
    ]
    for filename, text in invalid_evidence:
        image_path = screenshots_dir / filename
        if image_path.exists():
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(str(image_path), width=Inches(3.2 if "_mobile" in filename else 6.35))
            caption(doc, text)

    doc.add_heading('Technologies Used', level=1)
    tech = [
        ('Backend','Python, Flask, Flask-Login, Flask-WTF/CSRF, Flask-SQLAlchemy, Flask-Migrate/Alembic'),
        ('Frontend','HTML5, Jinja2, CSS3, Vanilla JavaScript'),
        ('Data/storage','SQLAlchemy; PostgreSQL for intended configuration; isolated SQLite in tests'),
        ('Media','Pillow, Flask file handling'),
        ('Verification','pytest, Node.js syntax check'),
    ]
    t = doc.add_table(rows=1, cols=2); t.style='Table Grid'
    t.rows[0].cells[0].text='Area'; t.rows[0].cells[1].text='Technology'
    for area,value in tech:
        c=t.add_row().cells; c[0].text=area; c[1].text=value

    doc.add_heading('Initial Project Prompt (Recovered Original)', level=1)
    doc.add_paragraph('Source: accessible local Copilot session history for the “fresh development” session. Wording below is reproduced from that record; no reconstruction was added.')
    add_code_box(doc, INITIAL_PROMPT)
    caption(doc, 'Figure 1. Recovered initial project prompt.')

    doc.add_page_break()
    doc.add_heading('Development Prompts — Phase-wise', level=1)
    for title, prompt, impl, files, status in PHASES:
        doc.add_heading(title, level=2)
        doc.add_paragraph('Original prompt (opening reproduced exactly):')
        add_code_box(doc,prompt)
        doc.add_paragraph('Purpose / implementation: ' + impl)
        doc.add_paragraph('Affected files/features: ' + files)
        doc.add_paragraph('Current status: ' + status)
        doc.add_paragraph('Relevant screenshot: No verified application screenshot available; see Screenshot_Checklist.md.')

    doc.add_heading('Additional Recovered Prompts', level=1)
    for title,prompt,impl,files,status in LATER_PROMPTS:
        doc.add_heading(title, level=2)
        doc.add_paragraph('Original prompt excerpt (opening reproduced exactly):')
        add_code_box(doc,prompt)
        doc.add_paragraph('Purpose / implementation: '+impl)
        doc.add_paragraph('Affected files/features: '+files)
        doc.add_paragraph('Current status: '+status)
        doc.add_paragraph('Relevant screenshot: No verified application screenshot available.')

    doc.add_page_break()
    doc.add_heading('Prompt Documentation Index', level=1)
    index = doc.add_table(rows=1, cols=5)
    index.style = 'Table Grid'
    for i,h in enumerate(('Prompt','Purpose','Implementation','Files/features','Status')):
        index.rows[0].cells[i].text=h
    for i,item in enumerate(PROJECT_PROMPTS,1):
        purpose,impl,files,status = prompt_documentation(item,i)
        row=index.add_row().cells
        row[0].text=str(i)
        row[1].text=purpose + ". " + impl
        row[2].text=impl
        row[3].text=files
        row[4].text=status
    doc.add_heading('Appendix A — Complete Recovered Prompt Record', level=1)
    doc.add_paragraph(
        f"{len(PROJECT_PROMPTS)} accessible user turns were found in the local Copilot session history "
        "for the project sessions. The text below is reproduced as stored; formatting and numbering are "
        "preserved where practical. These include development, follow-up, debugging and investigation turns."
    )
    for i, item in enumerate(PROJECT_PROMPTS, 1):
        title = item["prompt"].splitlines()[0][:100] if item["prompt"].splitlines() else "(empty prompt)"
        doc.add_heading(f'Prompt {i} — Session {item["session_id"][:8]}, turn {item["turn_index"]}', level=2)
        if item["prompt"].strip() == "Pasted text #1":
            doc.add_paragraph("Availability: Original pasted/attachment text is not recoverable; session contains only this placeholder.")
        doc.add_paragraph(title)
        add_code_box(doc, item["prompt"])
        doc.add_paragraph(
            f'Timestamp: {item["timestamp"]}; session: {item["session_id"]}; turn: {item["turn_index"]}'
        )

    doc.add_heading('Main Features Overview', level=1)
    rows=[
        ('Authentication','Registration/login/logout, hashing, session/login protection','Implemented and test-covered'),
        ('Posts/feed','Feed, create/detail, upload, likes/comments/saves','Source present; test-covered'),
        ('Stories','Create/view/delete/seen','Source present; test-covered'),
        ('Profiles/follows','View/edit, follow/unfollow/lists/search','Source present; test-covered'),
        ('Explore','Explore/search','Source present; test-covered'),
        ('Reels','Upload/feed/media/like/delete/share','Source present; codec/playback browser-dependent'),
        ('Messages','Conversations/send/read via polling','Source present; not WebSocket/SSE'),
        ('Notifications','List/read/read-all','Source present; test-covered'),
        ('Settings/saved','Account settings and saved posts','Source present'),
    ]
    t=doc.add_table(rows=1,cols=3); t.style='Table Grid'
    for i,h in enumerate(('Feature','Scope','Verified status')): t.rows[0].cells[i].text=h
    for row in rows:
        c=t.add_row().cells
        for i,x in enumerate(row): c[i].text=x

    doc.add_heading('Testing Summary', level=1)
    doc.add_paragraph('The project documentation records: complete pytest suite 60 passed, 0 failed; JavaScript syntax check passed. PostgreSQL was not contacted or modified, and tests used isolated in-memory SQLite. Browser visual verification and screenshot capture were unavailable and are not claimed.')
    doc.add_heading('Known Limitations', level=2)
    doc.add_paragraph('Responsive appearance and browser console behavior were not exhaustively screenshot-verified. Reel codec/playback can depend on browser/platform. Direct messages use polling. Normal PostgreSQL startup/schema state requires approved environment review.')

    doc.add_heading('Conclusion', level=1)
    doc.add_paragraph('The recovered project records and source audit indicate a broad Instagram-inspired implementation across authentication, social interactions, media, messaging and profile areas. Automated isolated checks are documented, while browser screenshots and exhaustive visual validation remain outstanding. This report intentionally distinguishes source/test evidence from visual confirmation.')

    doc.add_heading('Sources and Limitations Summary', level=1)
    doc.add_paragraph('Sources inspected: workspace Markdown reports (README.md, PROJECT_FINAL_STATUS.md, TESTING_REPORT.md), source/templates/tests/routes/models, requirements/configuration inventory, uploads, accessible local Copilot session history and the current session record.')
    doc.add_paragraph(f'Recovered: {len(PROJECT_PROMPTS)} accessible user turns from project-related local session history, with complete text reproduced in Appendix A.')
    doc.add_paragraph('Unavailable: the “Pasted text #1” turn has no underlying pasted/attachment text in the session record; no separate Phase 1 prompt was found apart from the initial/fresh-development prompt.')
    doc.add_paragraph('Screenshots available: none verified as application UI screenshots. Uploaded JPG/MP4 assets in uploads/ are application media, not screenshots. Reference screenshots mentioned in later prompts were not accessible in session storage.')
    doc.add_paragraph('Limitations: no browser automation/screenshot capture in the accessible environment; no database migration/reset/data modification; secrets and credentials were excluded.')

    path=OUT/'Instagram_Clone_Project_Report.docx'
    doc.save(path)
    return path


def build_pdf():
    path=OUT/'Instagram_Clone_Project_Report.pdf'
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='TitleCustom', parent=styles['Title'], alignment=TA_CENTER, fontSize=26, leading=31))
    styles.add(ParagraphStyle(name='H1Custom', parent=styles['Heading1'], fontSize=16, leading=19))
    styles.add(ParagraphStyle(name='H2Custom', parent=styles['Heading2'], fontSize=12, leading=15))
    styles.add(ParagraphStyle(name='Prompt', parent=styles['Code'], fontSize=6.5, leading=8, backColor=colors.HexColor('#F2F2F2'), leftIndent=8, rightIndent=8))
    doc=SimpleDocTemplate(str(path), pagesize=A4, rightMargin=0.55*inch,leftMargin=0.55*inch,topMargin=0.55*inch,bottomMargin=0.55*inch)
    story=[]
    story += [Spacer(1,1.8*inch),Paragraph('Instagram Clone',styles['TitleCustom']),Paragraph('Project Development Report',styles['Heading1']),Spacer(1,0.3*inch),Paragraph('University Project Report',styles['Heading2']),Spacer(1,0.2*inch),Paragraph('Prepared from verified workspace and accessible session records',styles['Normal']),PageBreak()]
    story += [Paragraph('Project Introduction',styles['H1Custom']),Paragraph('This report documents the Instagram Clone developed in the <i>InstaClone_new</i> workspace: a Flask/SQLAlchemy social application with responsive templates and Vanilla JavaScript. The project includes authentication, feed/posts, stories, profiles/follows, Explore/search, Reels, direct messages, notifications, saved posts and settings.',styles['Normal']),Paragraph('Verified Screenshot Evidence',styles['H1Custom']),Paragraph('The following images are genuine browser captures from the running existing application. Protected pages could not be captured without an authorized existing session and are not represented by substitute/login screenshots.',styles['Normal'])]
    screenshots_dir = OUT / "Screenshots"
    pdf_evidence = [
        ("01_login_desktop.png", "Figure 2. Login page — desktop (1366×768), genuine browser capture."),
        ("01_login_mobile.png", "Figure 3. Login page — mobile (390×844), genuine browser capture."),
        ("02_registration_desktop.png", "Figure 4. Registration page — desktop (1366×768), genuine browser capture."),
        ("02_registration_mobile.png", "Figure 5. Registration page — mobile (390×844), genuine browser capture."),
        ("01_login_desktop_invalid_credentials.png", "Figure 6. Login validation — desktop (1366×768), genuine invalid-credential attempt."),
        ("01_login_mobile_invalid_credentials.png", "Figure 7. Login validation — mobile (390×844), genuine invalid-credential attempt."),
    ]
    for filename, caption_text in pdf_evidence:
        image_path = screenshots_dir / filename
        if image_path.exists():
            if "_mobile" in filename:
                story += [RLImage(str(image_path), width=3.2*inch, height=6.9*inch), Paragraph(caption_text,styles['Normal']),Spacer(1,8)]
            else:
                story += [RLImage(str(image_path), width=6.7*inch, height=3.77*inch), Paragraph(caption_text,styles['Normal']),Spacer(1,8)]
    story += [Paragraph('Technologies Used',styles['H1Custom'])]
    tech=[['Area','Technology'],['Backend','Python, Flask, Flask-Login, Flask-WTF/CSRF, Flask-SQLAlchemy, Flask-Migrate/Alembic'],['Frontend','HTML5, Jinja2, CSS3, Vanilla JavaScript'],['Data/storage','SQLAlchemy; PostgreSQL intended; isolated SQLite in tests'],['Media','Pillow, Flask file handling'],['Verification','pytest, Node.js syntax check']]
    t=Table(tech,colWidths=[1.2*inch,5.5*inch],repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),0.5,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('VALIGN',(0,0),(-1,-1),'TOP'),('FONTSIZE',(0,0),(-1,-1),8)]))
    story += [t,PageBreak(),Paragraph('Initial Project Prompt (Recovered Original)',styles['H1Custom']),Paragraph('Source: accessible local Copilot session history for the “fresh development” session. Wording below is reproduced from that record.',styles['Normal']),Paragraph(INITIAL_PROMPT.replace('&','&amp;').replace('<','&lt;').replace('\n','<br/>'),styles['Prompt']),Paragraph('Figure 1. Recovered initial project prompt.',styles['Normal']),PageBreak()]
    story += [Paragraph('Development Prompts — Phase-wise',styles['H1Custom'])]
    for title,prompt,impl,files,status in PHASES:
        story += [Paragraph(title,styles['H2Custom']),Paragraph('Original prompt (opening reproduced exactly):',styles['Normal']),Paragraph(prompt.replace('&','&amp;').replace('<','&lt;').replace('\n','<br/>'),styles['Prompt']),Paragraph('<b>Purpose / implementation:</b> '+impl,styles['Normal']),Paragraph('<b>Affected files/features:</b> '+files,styles['Normal']),Paragraph('<b>Current status:</b> '+status,styles['Normal']),Paragraph('<b>Relevant screenshot:</b> No verified application screenshot available.',styles['Normal']),Spacer(1,8)]
    story += [Paragraph('Additional Recovered Prompts',styles['H1Custom'])]
    for title,prompt,impl,files,status in LATER_PROMPTS:
        story += [Paragraph(title,styles['H2Custom']),Paragraph('Original prompt excerpt (opening reproduced exactly):',styles['Normal']),Paragraph(prompt.replace('&','&amp;').replace('<','&lt;').replace('\n','<br/>'),styles['Prompt']),Paragraph('<b>Purpose / implementation:</b> '+impl,styles['Normal']),Paragraph('<b>Affected files/features:</b> '+files,styles['Normal']),Paragraph('<b>Current status:</b> '+status,styles['Normal']),Paragraph('<b>Relevant screenshot:</b> No verified application screenshot available.',styles['Normal'])]
    story += [PageBreak(),Paragraph('Prompt Documentation Index',styles['H1Custom'])]
    index_rows=[['Prompt','Purpose','Implementation/files','Status']]
    for i,item in enumerate(PROJECT_PROMPTS,1):
        purpose,impl,files,status = prompt_documentation(item,i)
        index_rows.append([str(i),purpose,impl+'; '+files,status])
    index_table=Table(index_rows,colWidths=[0.45*inch,1.45*inch,3.65*inch,1.15*inch],repeatRows=1)
    index_table.setStyle(TableStyle([('GRID',(0,0),(-1,-1),0.35,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('FONTSIZE',(0,0),(-1,-1),5.8),('VALIGN',(0,0),(-1,-1),'TOP')]))
    story += [index_table,PageBreak(),Paragraph('Appendix A — Complete Recovered Prompt Record',styles['H1Custom']),Paragraph(f"{len(PROJECT_PROMPTS)} accessible user turns were found in the local Copilot session history for the project sessions. Text below is reproduced as stored. These include development, follow-up, debugging and investigation turns.",styles['Normal'])]
    for i,item in enumerate(PROJECT_PROMPTS,1):
        first = item["prompt"].splitlines()[0][:100] if item["prompt"].splitlines() else "(empty prompt)"
        story += [Paragraph(f'Prompt {i} — Session {item["session_id"][:8]}, turn {item["turn_index"]}',styles['H2Custom']),Paragraph(first,styles['Normal'])]
        if item["prompt"].strip() == "Pasted text #1":
            story += [Paragraph("Availability: original pasted/attachment text is not recoverable; the session contains only this placeholder.",styles['Normal'])]
        story += [Paragraph(item["prompt"].replace('&','&amp;').replace('<','&lt;').replace('\n','<br/>'),styles['Prompt']),Paragraph(f'Timestamp: {item["timestamp"]}; session: {item["session_id"]}; turn: {item["turn_index"]}',styles['Normal']),Spacer(1,8)]
    story += [PageBreak(),Paragraph('Main Features Overview',styles['H1Custom'])]
    feature_rows=[['Feature','Scope','Verified status'],['Authentication','Registration/login/logout, hashing, login protection','Implemented and test-covered'],['Posts/feed','Feed, create/detail, uploads, likes/comments/saves','Source present; test-covered'],['Stories','Create/view/delete/seen','Source present; test-covered'],['Profiles/follows','View/edit, follow/unfollow/lists/search','Source present; test-covered'],['Explore','Explore/search','Source present; test-covered'],['Reels','Upload/feed/media/like/delete/share','Source present; playback browser-dependent'],['Messages','Conversations/send/read via polling','Source present; not push real-time'],['Notifications','List/read/read-all','Source present; test-covered'],['Settings/saved','Account settings and saved posts','Source present']]
    ft=Table(feature_rows,colWidths=[1.15*inch,3.15*inch,2.4*inch],repeatRows=1)
    ft.setStyle(TableStyle([('GRID',(0,0),(-1,-1),0.5,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('FONTSIZE',(0,0),(-1,-1),7),('VALIGN',(0,0),(-1,-1),'TOP')]))
    story += [ft,Paragraph('Testing Summary',styles['H1Custom']),Paragraph('The project documentation records: complete pytest suite 60 passed, 0 failed; JavaScript syntax check passed. PostgreSQL was not contacted or modified, and tests used isolated in-memory SQLite. Browser visual verification and screenshot capture were unavailable and are not claimed.',styles['Normal']),Paragraph('Known Limitations',styles['H2Custom']),Paragraph('Responsive appearance and browser console behavior were not exhaustively screenshot-verified. Reel codec/playback can depend on browser/platform. Direct messages use polling. Normal PostgreSQL startup/schema state requires approved environment review.',styles['Normal']),Paragraph('Conclusion',styles['H1Custom']),Paragraph('The recovered project records and source audit indicate a broad Instagram-inspired implementation across authentication, social interactions, media, messaging and profile areas. Automated isolated checks are documented, while browser screenshots and exhaustive visual validation remain outstanding.',styles['Normal']),Paragraph('Sources and Limitations Summary',styles['H1Custom']),Paragraph('Sources inspected: workspace Markdown reports, source/templates/tests/routes/models, requirements/configuration inventory, uploads, accessible local Copilot session history and the current session record.',styles['Normal']),Paragraph(f'Recovered: {len(PROJECT_PROMPTS)} accessible user turns from project-related local session history, with complete text reproduced in Appendix A.',styles['Normal']),Paragraph('Unavailable: the “Pasted text #1” turn has no underlying pasted/attachment text in the session record; no separate Phase 1 prompt was found apart from the initial/fresh-development prompt.',styles['Normal']),Paragraph('Screenshots available: none verified as application UI screenshots. Uploaded media are application assets, not screenshots.',styles['Normal']),Paragraph('Limitations: no browser automation/screenshot capture in the accessible environment; no database migration/reset/data modification; secrets and credentials excluded.',styles['Normal'])]
    def on_page(canvas,doc):
        canvas.saveState(); canvas.setFont('Helvetica',8); canvas.drawRightString(A4[0]-0.55*inch,0.35*inch,f'Page {doc.page}')
        canvas.restoreState()
    doc.build(story,onFirstPage=on_page,onLaterPages=on_page)


if __name__ == '__main__':
    build_docx()
    build_pdf()
    checklist = OUT / 'Screenshot_Checklist.md'
    checklist.write_text("""# Screenshot Checklist

No verified application UI screenshots were found in the workspace or accessible Copilot session storage. Uploaded JPG/MP4 files under `uploads/` are application media and not UI screenshots. Do not use them as report screenshots.

## Controlled capture process

Use an approved isolated test environment, non-sensitive test accounts/content, and a browser where application access is authorized. Do not point browser testing at production data or reveal `.env`, credentials, tokens, cookies or database URLs. Capture the normal state and key validation/error state without personal data visible.

Record for every image: route/page, desktop/mobile viewport, browser and version, date/time, capture tool, and visual-check result. Only label a file as a screenshot if it is a real browser capture.

## Required captures

| Page/route | Desktop instruction | Mobile instruction | Required states |
|---|---|---|---|
| Login (`/auth/login`) | 1366×768: full centered login page | 390×844: full page and keyboard-safe layout | Normal; invalid credentials |
| Registration (`/auth/register`) | 1366×768: full page | 390×844: full page | Normal; validation error |
| Home/feed (`/`) | 1440×900: sidebar, feed and stories | 390×844: top/bottom navigation and feed | Loaded feed; empty feed |
| Create post (`/create`) | 1366×768: upload/form | 390×844: upload/form | Initial; file selected; validation |
| Post detail (`/posts/<id>`) | 1440×900: post and comments | 390×844: post/comments | Normal; comment input |
| Explore/search (`/explore`, `/api/search`) | 1366×768: grid/search | 390×844: grid/search | Results; no results |
| Reels (`/reels`) | 1366×768: desktop Reels layout | 390×844: vertical Reels layout | Loaded; controls; codec/unavailable state |
| Messages inbox (`/direct`) | 1366×768: conversation/navigation layout | 390×844: inbox layout | Populated; empty |
| Messages chat (`/direct`, conversation UI) | 1366×768: desktop conversation and thread | 390×844: thread | Sent/received; empty; read/polling state |
| Notifications (`/notifications`) | 1366×768: notification list | 390×844: notification list | Unread/read; empty |
| Own profile (`/profile`) | 1440×900: profile header/grid/actions | 390×844: header/grid/actions | Posts; saved entry if visible |
| Other profile (`/profile/<username>`) | 1440×900: profile/follow state | 390×844: profile/follow state | Follow and unfollow states |
| Edit profile (`/profile/edit`) | 1366×768: form | 390×844: form | Normal; validation |
| Followers/following (`/profile/<username>/followers`, following) | 1366×768: list | 390×844: list | Populated/empty |
| Saved posts (`/profile/<username>/saved`) | 1366×768: grid | 390×844: grid | Populated/empty |
| Settings (`/settings`) | 1366×768: settings form | 390×844: settings form | Profile/password sections; validation |
| Story create (`/stories/create`) | 1366×768: upload/form | 390×844: upload/form | Initial; selected media |
| Story viewer (`/stories/viewer/<user_id>`) | 1366×768: viewer | 390×844: full-screen viewer | Viewed/next/empty state |

## Additional responsive checks

Capture at 375×812, 430×932, 768×1024 and 1920×1080 for at least Home, Profile and Navigation. For desktop-specific sidebar verification use 1366×768 and 1440×900. For narrow-phone overflow use 320×568 if supported.

## Missing screenshots

- Login, registration and all major application pages: not verified/available.
- Supplied reference screenshots mentioned in historical prompts: not accessible.
- Actual UI screenshot count: 0.
""", encoding='utf-8')
    print(OUT)
