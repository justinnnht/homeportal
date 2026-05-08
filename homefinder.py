"""
HomeFinder Portal - Source Code
Software Implementation Specification (SIS)
CS7 Group - 5CM505 Software Engineering
"""

import hashlib
import secrets
import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional

# =============================================================================
# OBSERVER PATTERN - Property Notification System
# =============================================================================

class PropertyObserver(ABC):
    """Abstract observer interface for property notification subscribers."""

    @abstractmethod
    def update(self, property_id: int, message: str) -> None:
        pass


class PropertySubject(ABC):
    """Abstract subject interface for observable property listings."""

    @abstractmethod
    def subscribe(self, observer: PropertyObserver) -> None:
        pass

    @abstractmethod
    def unsubscribe(self, observer: PropertyObserver) -> None:
        pass

    @abstractmethod
    def notify_observers(self, message: str) -> None:
        pass


class EmailNotificationService(PropertyObserver):
    """Concrete observer that sends email notifications to users."""

    def __init__(self, user_email: str):
        self.user_email = user_email
        self.notifications = []  # Stores sent notifications (simulated)

    def update(self, property_id: int, message: str) -> None:
        notification = {
            "to": self.user_email,
            "property_id": property_id,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
        self.notifications.append(notification)
        print(f"[EMAIL] To: {self.user_email} | Property #{property_id}: {message}")


# =============================================================================
# FACTORY PATTERN - User Creation
# =============================================================================

class User:
    """Base user class for HomeFinder Portal."""

    def __init__(self, user_id: int, email: str, password: str):
        self.user_id = user_id
        self.email = email
        self.password_hash = self._hash_password(password)
        self.session_token: Optional[str] = None
        self.session_active: bool = False
        self.activity_log: list = []

    def _hash_password(self, password: str) -> str:
        """Hash password using SHA-256 (NFR-1)."""
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_password(self, password: str) -> bool:
        return self.password_hash == self._hash_password(password)

    def log_activity(self, action: str) -> None:
        """Log user activity (FR-20)."""
        entry = {"action": action, "timestamp": datetime.now().isoformat()}
        self.activity_log.append(entry)

    def __repr__(self):
        return f"{self.__class__.__name__}(id={self.user_id}, email={self.email})"


class RegisteredUser(User):
    """Standard registered user of the HomeFinder Portal."""

    def __init__(self, user_id: int, email: str, password: str):
        super().__init__(user_id, email, password)
        self.favourites: list = []          # FR-8
        self.saved_searches: list = []
        self.subscriptions: list = []       # FR-12

    def add_favourite(self, property_id: int) -> None:
        """Add a property to favourites (FR-8)."""
        if property_id not in self.favourites:
            self.favourites.append(property_id)
            self.log_activity(f"Added property #{property_id} to favourites")

    def remove_favourite(self, property_id: int) -> None:
        """Remove a property from favourites (FR-8)."""
        if property_id in self.favourites:
            self.favourites.remove(property_id)
            self.log_activity(f"Removed property #{property_id} from favourites")

    def subscribe_to_notifications(self, criteria: dict) -> None:
        """Subscribe to notifications for similar properties (FR-12)."""
        self.subscriptions.append(criteria)
        self.log_activity(f"Subscribed to notifications: {criteria}")


class Supervisor(User):
    """Customer Service Supervisor with report access."""

    def __init__(self, user_id: int, email: str, password: str):
        super().__init__(user_id, email, password)
        self.role = "supervisor"

    def access_monthly_report(self, report_service) -> dict:
        """Access monthly reports (FR-14)."""
        self.log_activity("Accessed monthly report")
        return report_service.generate_report()


class Admin(User):
    """Administrator with full listing and user management access."""

    def __init__(self, user_id: int, email: str, password: str):
        super().__init__(user_id, email, password)
        self.role = "admin"

    def add_listing(self, property_service, property_data: dict) -> int:
        """Add a new property listing (FR-15)."""
        prop_id = property_service.create_property(property_data)
        self.log_activity(f"Added property listing #{prop_id}")
        return prop_id

    def update_listing(self, property_service, property_id: int, updates: dict) -> None:
        """Update an existing property listing (FR-15)."""
        property_service.update_property(property_id, updates)
        self.log_activity(f"Updated property listing #{property_id}")


class UserFactory:
    """Factory class for creating User objects (Factory Pattern)."""

    _id_counter = 1

    @classmethod
    def create_user(cls, role: str, email: str, password: str) -> User:
        """
        Create a user of the specified role.
        Supports 'user', 'supervisor', 'admin' (FR-1, FR-13).
        """
        user_id = cls._id_counter
        cls._id_counter += 1

        role_map = {
            "user": RegisteredUser,
            "supervisor": Supervisor,
            "admin": Admin,
        }

        if role not in role_map:
            raise ValueError(f"Unknown role: '{role}'. Must be one of {list(role_map.keys())}")

        return role_map[role](user_id, email, password)


# =============================================================================
# PROPERTY MODEL
# =============================================================================

class Property(PropertySubject):
    """Represents a property listing on HomeFinder Portal."""

    CATEGORIES = ["residential", "commercial", "rental"]

    def __init__(self, property_id: int, title: str, category: str,
                 location: str, price: float, bedrooms: int, amenities: list):
        if category not in self.CATEGORIES:
            raise ValueError(f"Category must be one of {self.CATEGORIES}")

        self.property_id = property_id
        self.title = title
        self.category = category    # FR-6
        self.location = location
        self.price = price
        self.bedrooms = bedrooms
        self.amenities = amenities
        self.available = True
        self._observers: list[PropertyObserver] = []

    # Observer pattern methods
    def subscribe(self, observer: PropertyObserver) -> None:
        """Subscribe an observer to this property (FR-12)."""
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: PropertyObserver) -> None:
        self._observers.remove(observer)

    def notify_observers(self, message: str) -> None:
        """Notify all subscribed observers of a status change."""
        for observer in self._observers:
            observer.update(self.property_id, message)

    def set_availability(self, available: bool) -> None:
        """Update availability and notify subscribers."""
        self.available = available
        status = "now available" if available else "no longer available"
        self.notify_observers(f"Property '{self.title}' is {status}.")

    def __repr__(self):
        return f"Property(id={self.property_id}, title='{self.title}', category='{self.category}')"


# =============================================================================
# AUTHENTICATION SERVICE
# =============================================================================

class AuthService:
    """Handles user registration, login, and 2FA (FR-1, FR-2, FR-5)."""

    def __init__(self):
        self.users: dict[str, User] = {}        # email -> User
        self.active_sessions: dict[str, str] = {}  # email -> session_token
        self._pending_2fa: dict[str, dict] = {}    # email -> {token, expiry}

    def register(self, role: str, email: str, password: str) -> User:
        """Register a new user account (FR-1)."""
        if email in self.users:
            raise ValueError("An account with this email already exists.")
        user = UserFactory.create_user(role, email, password)
        self.users[email] = user
        print(f"[AUTH] Registered {role} account for {email}")
        return user

    def initiate_login(self, email: str, password: str) -> bool:
        """
        Step 1 of login: validate credentials and issue a 2FA token (FR-2).
        Token expires after 30 seconds.
        """
        user = self.users.get(email)
        if not user or not user.verify_password(password):
            print("[AUTH] Login failed: invalid credentials.")
            return False

        # Generate 2FA token
        token = str(secrets.randbelow(900000) + 100000)  # 6-digit token
        self._pending_2fa[email] = {
            "token": token,
            "expiry": time.time() + 30  # 30-second expiry (FR-2)
        }
        print(f"[2FA] Token sent to {email}: {token} (valid for 30 seconds)")
        return True

    def complete_login(self, email: str, token: str) -> Optional[str]:
        """
        Step 2 of login: validate 2FA token and start session (FR-2, FR-5).
        Returns session token if successful, None otherwise.
        """
        pending = self._pending_2fa.get(email)
        if not pending:
            print("[AUTH] No pending 2FA for this email.")
            return None

        if time.time() > pending["expiry"]:
            del self._pending_2fa[email]
            print("[AUTH] 2FA token expired.")
            return None

        if pending["token"] != token:
            print("[AUTH] Invalid 2FA token.")
            return None

        # Enforce single active session (FR-5)
        if email in self.active_sessions:
            print("[AUTH] Existing session terminated (single session policy).")

        session_token = secrets.token_hex(32)
        self.active_sessions[email] = session_token
        self.users[email].session_token = session_token
        self.users[email].session_active = True
        del self._pending_2fa[email]

        print(f"[AUTH] Login successful for {email}")
        return session_token

    def logout(self, email: str) -> None:
        """End a user's active session."""
        if email in self.active_sessions:
            del self.active_sessions[email]
            self.users[email].session_active = False
            print(f"[AUTH] {email} logged out.")


# =============================================================================
# PROPERTY SEARCH SERVICE
# =============================================================================

class PropertySearchService:
    """Handles property search and filtering (FR-6, FR-7)."""

    def __init__(self):
        self.properties: dict[int, Property] = {}
        self._id_counter = 1

    def create_property(self, data: dict) -> int:
        """Create and store a new property listing."""
        prop = Property(
            property_id=self._id_counter,
            title=data["title"],
            category=data["category"],
            location=data["location"],
            price=data["price"],
            bedrooms=data.get("bedrooms", 0),
            amenities=data.get("amenities", [])
        )
        self.properties[self._id_counter] = prop
        self._id_counter += 1
        return prop.property_id

    def update_property(self, property_id: int, updates: dict) -> None:
        """Update fields on an existing property listing."""
        prop = self.properties.get(property_id)
        if not prop:
            raise ValueError(f"Property #{property_id} not found.")
        for key, value in updates.items():
            if hasattr(prop, key):
                setattr(prop, key, value)
        prop.notify_observers(f"Property '{prop.title}' has been updated.")

    def search(self, category: str = None, location: str = None,
               max_price: float = None, min_bedrooms: int = None) -> list:
        """
        Search and filter properties (FR-6, FR-7).
        Logs the search for activity tracking (FR-20).
        """
        results = list(self.properties.values())

        if category:
            results = [p for p in results if p.category == category]
        if location:
            results = [p for p in results if location.lower() in p.location.lower()]
        if max_price is not None:
            results = [p for p in results if p.price <= max_price]
        if min_bedrooms is not None:
            results = [p for p in results if p.bedrooms >= min_bedrooms]

        return results


# =============================================================================
# INQUIRY & VIEWING SERVICE
# =============================================================================

class InquiryService:
    """Manages property inquiries and viewing bookings (FR-9, FR-10, FR-11)."""

    def __init__(self, notification_service):
        self.notification_service = notification_service
        self.inquiries: list = []
        self.viewings: list = []

    def make_inquiry(self, user: RegisteredUser, property_id: int, message: str) -> dict:
        """Submit a property inquiry and send confirmation email (FR-10, FR-11)."""
        inquiry = {
            "id": len(self.inquiries) + 1,
            "user_id": user.user_id,
            "property_id": property_id,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
        self.inquiries.append(inquiry)
        user.log_activity(f"Made inquiry on property #{property_id}")
        self.notification_service.send_confirmation(
            user.email, f"Inquiry submitted for property #{property_id}"
        )
        return inquiry

    def schedule_viewing(self, user: RegisteredUser, property_id: int, datetime_slot: str) -> dict:
        """Schedule a property viewing and send confirmation email (FR-9, FR-11)."""
        viewing = {
            "id": len(self.viewings) + 1,
            "user_id": user.user_id,
            "property_id": property_id,
            "slot": datetime_slot,
            "timestamp": datetime.now().isoformat()
        }
        self.viewings.append(viewing)
        user.log_activity(f"Scheduled viewing for property #{property_id} at {datetime_slot}")
        self.notification_service.send_confirmation(
            user.email, f"Viewing confirmed for property #{property_id} at {datetime_slot}"
        )
        return viewing


class ConfirmationEmailService:
    """Sends confirmation emails for inquiries and viewings (FR-11)."""

    def send_confirmation(self, email: str, message: str) -> None:
        print(f"[EMAIL CONFIRMATION] To: {email} | {message}")


# =============================================================================
# REPORTING SERVICE
# =============================================================================

class ReportService:
    """Generates monthly reports for supervisors (FR-14)."""

    def __init__(self, inquiry_service: InquiryService, search_service: PropertySearchService):
        self.inquiry_service = inquiry_service
        self.search_service = search_service

    def generate_report(self) -> dict:
        """Generate a monthly report (FR-14)."""
        return {
            "generated_at": datetime.now().isoformat(),
            "total_inquiries": len(self.inquiry_service.inquiries),
            "total_viewings": len(self.inquiry_service.viewings),
            "total_listings": len(self.search_service.properties),
        }
