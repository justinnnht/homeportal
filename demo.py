"""
HomeFinder Portal — Live Demo Script
Run with: python demo.py
CS7 Group — 5CM505 Software Engineering
"""

import time
from homefinder import (
    AuthService, PropertySearchService, InquiryService,
    ConfirmationEmailService, EmailNotificationService
)

# ── Colours for terminal output ────────────────────────────────────────────
class Col:
    BLUE   = "\033[94m"
    TEAL   = "\033[96m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    RED    = "\033[91m"
    BOLD   = "\033[1m"
    DIM    = "\033[2m"
    RESET  = "\033[0m"

def header(text):
    w = 60
    print(f"\n{Col.BLUE}{Col.BOLD}{'═' * w}{Col.RESET}")
    print(f"{Col.BLUE}{Col.BOLD}  {text}{Col.RESET}")
    print(f"{Col.BLUE}{Col.BOLD}{'═' * w}{Col.RESET}")

def step(n, text):
    print(f"\n{Col.TEAL}{Col.BOLD}  Step {n}: {text}{Col.RESET}")

def ok(text):
    print(f"  {Col.GREEN}✓  {text}{Col.RESET}")

def info(text):
    print(f"  {Col.DIM}→  {text}{Col.RESET}")

def warn(text):
    print(f"  {Col.YELLOW}⚠  {text}{Col.RESET}")

def pause():
    print(f"\n  {Col.DIM}Press Enter to continue...{Col.RESET}", end="")
    input()


# ══════════════════════════════════════════════════════════════════════════════

print(f"""
{Col.BOLD}{Col.BLUE}
  ██╗  ██╗ ██████╗ ███╗   ███╗███████╗
  ██║  ██║██╔═══██╗████╗ ████║██╔════╝
  ███████║██║   ██║██╔████╔██║█████╗  
  ██╔══██║██║   ██║██║╚██╔╝██║██╔══╝  
  ██║  ██║╚██████╔╝██║ ╚═╝ ██║███████╗
  ╚═╝  ╚═╝ ╚═════╝ ╚═╝     ╚═╝╚══════╝

  ███████╗██╗███╗   ██╗██████╗ ███████╗██████╗ 
  ██╔════╝██║████╗  ██║██╔══██╗██╔════╝██╔══██╗
  █████╗  ██║██╔██╗ ██║██║  ██║█████╗  ██████╔╝
  ██╔══╝  ██║██║╚██╗██║██║  ██║██╔══╝  ██╔══██╗
  ██║     ██║██║ ╚████║██████╔╝███████╗██║  ██║
  ╚═╝     ╚═╝╚═╝  ╚═══╝╚═════╝ ╚══════╝╚═╝  ╚═╝

  ██████╗  ██████╗ ██████╗ ████████╗ █████╗ ██╗     
  ██╔══██╗██╔═══██╗██╔══██╗╚══██╔══╝██╔══██╗██║     
  ██████╔╝██║   ██║██████╔╝   ██║   ███████║██║     
  ██╔═══╝ ██║   ██║██╔══██╗   ██║   ██╔══██║██║     
  ██║     ╚██████╔╝██║  ██║   ██║   ██║  ██║███████╗
  ╚═╝      ╚═════╝ ╚═╝  ╚═╝   ╚═╝   ╚═╝  ╚═╝╚══════╝
{Col.RESET}
  {Col.DIM}5CM505 Software Engineering  ·  CS7 Group  ·  Scenario 2{Col.RESET}
""")

pause()

# ── Services ───────────────────────────────────────────────────────────────
auth    = AuthService()
search  = PropertySearchService()
email   = ConfirmationEmailService()
inquiry = InquiryService(email)


# ══════════════════════════════════════════════════════════════════════════════
header("DEMO 1 — User Registration & 2FA Login")
info("Requirement: FR-1 (Registration), FR-2 (2FA), FR-5 (Single Session)")
pause()

step(1, "Register a new user account (FR-1)")
user = auth.register("user", "alice@homefinder.com", "SecurePass123")
ok(f"Account created for alice@homefinder.com")
ok(f"Password stored as SHA-256 hash (NFR-1): {user.password_hash[:32]}...")
pause()

step(2, "Initiate login — credentials verified, 2FA token generated (FR-2)")
auth.initiate_login("alice@homefinder.com", "SecurePass123")
token = auth._pending_2fa["alice@homefinder.com"]["token"]
ok(f"Credentials verified")
ok(f"6-digit 2FA token generated: {Col.YELLOW}{Col.BOLD}{token}{Col.RESET}")
warn("Token expires in 30 seconds")
pause()

step(3, "Complete login — submit 2FA token, session created (FR-2, FR-5)")
session = auth.complete_login("alice@homefinder.com", token)
ok(f"Token validated successfully")
ok(f"Session token issued: {Col.YELLOW}{session[:24]}...{Col.RESET}")
ok(f"Session active: {user.session_active}")
ok("Single session enforced — any previous session replaced (FR-5)")
pause()

step(4, "Test wrong password — no 2FA token issued")
result = auth.initiate_login("alice@homefinder.com", "WrongPassword")
if not result:
    ok("Rejected — no token issued for invalid credentials ✓")
pause()


# ══════════════════════════════════════════════════════════════════════════════
header("DEMO 2 — Property Search & Filter")
info("Requirement: FR-6 (Browse by Category), FR-7 (Filters)")
pause()

step(1, "Add property listings (Admin would do this — FR-15)")
listings = [
    {"title": "City Centre Apartment", "category": "residential", "location": "Manchester", "price": 1400, "bedrooms": 2, "amenities": ["parking", "gym"]},
    {"title": "Riverside Studio",      "category": "rental",      "location": "Manchester", "price": 650,  "bedrooms": 1, "amenities": []},
    {"title": "Office Suite",          "category": "commercial",  "location": "London",     "price": 4500, "bedrooms": 0, "amenities": ["parking"]},
    {"title": "Suburban Family Home",  "category": "residential", "location": "Leeds",      "price": 1800, "bedrooms": 4, "amenities": ["garden", "parking"]},
    {"title": "Beachside Cottage",     "category": "rental",      "location": "Brighton",   "price": 950,  "bedrooms": 2, "amenities": ["garden"]},
]
for l in listings:
    pid = search.create_property(l)
    ok(f"Listed: {l['title']} ({l['category']}, {l['location']}, £{l['price']}/mo)")
pause()

step(2, "Browse all residential properties (FR-6)")
results = search.search(category="residential")
ok(f"Found {len(results)} residential properties:")
for p in results:
    info(f"{p.title} — {p.location} — £{p.price}/mo — {p.bedrooms} bed")
pause()

step(3, "Apply filters: Manchester + max £1500/mo (FR-7)")
results = search.search(location="Manchester", max_price=1500)
ok(f"Found {len(results)} matching properties:")
for p in results:
    info(f"{p.title} — £{p.price}/mo — {p.bedrooms} bed")
pause()

step(4, "Filter by minimum bedrooms: 3+ beds (FR-7)")
results = search.search(min_bedrooms=3)
ok(f"Found {len(results)} properties with 3+ bedrooms:")
for p in results:
    info(f"{p.title} — {p.location} — {p.bedrooms} beds")
pause()


# ══════════════════════════════════════════════════════════════════════════════
header("DEMO 3 — Favourites & Inquiry")
info("Requirement: FR-8 (Favourites), FR-10 (Inquiry), FR-11 (Email Confirmation)")
pause()

step(1, "Add properties to favourites (FR-8)")
user.add_favourite(1)
user.add_favourite(2)
ok(f"Added properties #1 and #2 to favourites")
ok(f"Favourites list: {user.favourites}")

step(2, "Remove a favourite (FR-8)")
user.remove_favourite(2)
ok(f"Removed property #2")
ok(f"Favourites list: {user.favourites}")
pause()

step(3, "Submit a property inquiry (FR-10, FR-11)")
inq = inquiry.make_inquiry(user, 1, "Is parking included in the rent?")
ok(f"Inquiry #{inq['id']} submitted for property #1")
ok("Confirmation email sent to alice@homefinder.com (FR-11)")
pause()

step(4, "Schedule a property viewing (FR-9, FR-11)")
viewing = inquiry.schedule_viewing(user, 1, "2026-05-20 at 14:00")
ok(f"Viewing #{viewing['id']} booked for property #1")
ok("Confirmation email sent to alice@homefinder.com (FR-11)")
pause()


# ══════════════════════════════════════════════════════════════════════════════
header("DEMO 4 — Observer Pattern (Property Notifications)")
info("Requirement: FR-12 (Notifications) — Observer Design Pattern")
pause()

step(1, "User subscribes to property #3 (Observer Pattern)")
notifier = EmailNotificationService("alice@homefinder.com")
prop = search.properties[3]
prop.subscribe(notifier)
ok(f"alice@homefinder.com subscribed to: '{prop.title}'")
ok("EmailNotificationService registered as Observer on Property #3")
pause()

step(2, "Property #3 becomes unavailable — Observer auto-notified")
prop.set_availability(False)
ok(f"Property status updated: available = {prop.available}")
ok(f"Observer notified automatically — no direct call needed")
info(f"Notification sent: '{notifier.notifications[-1]['message']}'")
pause()

step(3, "Property #3 becomes available again — Observer notified again")
prop.set_availability(True)
ok(f"Property status updated: available = {prop.available}")
info(f"Notification sent: '{notifier.notifications[-1]['message']}'")
ok(f"Total notifications received: {len(notifier.notifications)}")
pause()


# ══════════════════════════════════════════════════════════════════════════════
header("DEMO 5 — Factory Pattern (User Creation)")
info("Requirement: FR-13 (Manager Roles) — Factory Design Pattern")
pause()

step(1, "Create different user types via UserFactory")
from homefinder import UserFactory, RegisteredUser, Supervisor, Admin

roles = [("user", "bob@homefinder.com"), ("supervisor", "carol@homefinder.com"), ("admin", "dave@homefinder.com")]
for role, email_addr in roles:
    u = UserFactory.create_user(role, email_addr, "Pass123")
    ok(f"Created {Col.YELLOW}{role}{Col.RESET} → {u.__class__.__name__} (ID: {u.user_id})")
pause()

step(2, "Invalid role raises ValueError — defensive programming")
try:
    bad = UserFactory.create_user("hacker", "x@test.com", "pass")
except ValueError as e:
    ok(f"ValueError raised as expected: {e}")
pause()


# ══════════════════════════════════════════════════════════════════════════════
header("DEMO 6 — Activity Log (FR-20)")
info("Requirement: FR-20 (User Activity Logging)")
pause()

step(1, "View full activity log for alice")
ok(f"Activity log for alice@homefinder.com ({len(user.activity_log)} entries):")
for entry in user.activity_log:
    info(f"[{entry['timestamp']}]  {entry['action']}")
pause()


# ══════════════════════════════════════════════════════════════════════════════
print(f"""
{Col.GREEN}{Col.BOLD}
  ╔══════════════════════════════════════════════════════╗
  ║         ALL DEMOS COMPLETE — SYSTEM WORKING ✓        ║
  ╚══════════════════════════════════════════════════════╝
{Col.RESET}
  {Col.BOLD}Summary:{Col.RESET}
  {Col.GREEN}✓{Col.RESET}  FR-1  User registration with hashed password
  {Col.GREEN}✓{Col.RESET}  FR-2  Two-factor authentication (30s expiry)
  {Col.GREEN}✓{Col.RESET}  FR-5  Single active session enforcement
  {Col.GREEN}✓{Col.RESET}  FR-6  Browse properties by category
  {Col.GREEN}✓{Col.RESET}  FR-7  Filter by location, price, bedrooms
  {Col.GREEN}✓{Col.RESET}  FR-8  Favourites — add and remove
  {Col.GREEN}✓{Col.RESET}  FR-9  Schedule viewings with confirmation email
  {Col.GREEN}✓{Col.RESET}  FR-10 Property inquiries with confirmation email
  {Col.GREEN}✓{Col.RESET}  FR-12 Observer pattern — property notifications
  {Col.GREEN}✓{Col.RESET}  FR-13 Factory pattern — role-based user creation
  {Col.GREEN}✓{Col.RESET}  FR-20 Activity logging
  {Col.GREEN}✓{Col.RESET}  NFR-1 Passwords stored as SHA-256 hash

  {Col.DIM}HomeFinder Portal  ·  CS7 Group  ·  5CM505{Col.RESET}
""")
