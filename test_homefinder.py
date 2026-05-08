"""
HomeFinder Portal - Test Suite
Unit Tests and Integration Tests
CS7 Group - 5CM505 Software Engineering
"""

import unittest
from homefinder import (
    AuthService, UserFactory, PropertySearchService,
    InquiryService, ConfirmationEmailService,
    EmailNotificationService, ReportService, Property
)


# =============================================================================
# UNIT TESTS
# =============================================================================

class TestUserRegistrationAndLogin(unittest.TestCase):
    """Unit tests for FR-1 (Registration) and FR-2 (2FA Login)."""

    def setUp(self):
        self.auth = AuthService()

    def test_register_user_success(self):
        """TC-U1: Valid registration creates a user with hashed password."""
        user = self.auth.register("user", "test@homefinder.com", "SecurePass123")
        self.assertIn("test@homefinder.com", self.auth.users)
        # Password must be stored as hash, not plaintext (NFR-1)
        self.assertNotEqual(user.password_hash, "SecurePass123")

    def test_register_duplicate_email_raises_error(self):
        """TC-U2: Registering with an existing email raises ValueError."""
        self.auth.register("user", "dupe@homefinder.com", "Pass1")
        with self.assertRaises(ValueError):
            self.auth.register("user", "dupe@homefinder.com", "Pass2")

    def test_login_invalid_credentials(self):
        """TC-U3: Login with wrong password does not issue a 2FA token."""
        self.auth.register("user", "user@homefinder.com", "RealPass")
        result = self.auth.initiate_login("user@homefinder.com", "WrongPass")
        self.assertFalse(result)
        self.assertNotIn("user@homefinder.com", self.auth._pending_2fa)

    def test_2fa_token_issued_on_valid_credentials(self):
        """TC-U4: Valid credentials trigger a 2FA token (FR-2)."""
        self.auth.register("user", "user2@homefinder.com", "RealPass")
        result = self.auth.initiate_login("user2@homefinder.com", "RealPass")
        self.assertTrue(result)
        self.assertIn("user2@homefinder.com", self.auth._pending_2fa)

    def test_single_active_session_enforced(self):
        """TC-U5: Only one active session allowed per user (FR-5)."""
        self.auth.register("user", "single@homefinder.com", "Pass123")
        self.auth.initiate_login("single@homefinder.com", "Pass123")
        token = self.auth._pending_2fa["single@homefinder.com"]["token"]
        session1 = self.auth.complete_login("single@homefinder.com", token)

        # Second login should replace first session
        self.auth.initiate_login("single@homefinder.com", "Pass123")
        token2 = self.auth._pending_2fa["single@homefinder.com"]["token"]
        session2 = self.auth.complete_login("single@homefinder.com", token2)

        self.assertNotEqual(session1, session2)
        self.assertEqual(self.auth.active_sessions["single@homefinder.com"], session2)


class TestPropertySearch(unittest.TestCase):
    """Unit tests for FR-6 (Browse) and FR-7 (Filters)."""

    def setUp(self):
        self.search_service = PropertySearchService()
        self.search_service.create_property({
            "title": "City Centre Flat", "category": "residential",
            "location": "Manchester", "price": 1200, "bedrooms": 2, "amenities": ["parking"]
        })
        self.search_service.create_property({
            "title": "Office Suite", "category": "commercial",
            "location": "London", "price": 5000, "bedrooms": 0, "amenities": []
        })
        self.search_service.create_property({
            "title": "Studio Rental", "category": "rental",
            "location": "Manchester", "price": 700, "bedrooms": 1, "amenities": []
        })

    def test_search_by_category(self):
        """TC-U6: Filtering by category returns only matching properties (FR-6)."""
        results = self.search_service.search(category="residential")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].title, "City Centre Flat")

    def test_search_by_location(self):
        """TC-U7: Filtering by location returns properties in that area (FR-7)."""
        results = self.search_service.search(location="Manchester")
        self.assertEqual(len(results), 2)

    def test_search_by_max_price(self):
        """TC-U8: Price filter excludes properties above the maximum (FR-7)."""
        results = self.search_service.search(max_price=800)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].title, "Studio Rental")

    def test_search_combined_filters(self):
        """TC-U9: Combined filters narrow results correctly (FR-7)."""
        results = self.search_service.search(category="residential", location="Manchester")
        self.assertEqual(len(results), 1)

    def test_invalid_category_raises_error(self):
        """TC-U10: Creating a property with invalid category raises ValueError."""
        with self.assertRaises(ValueError):
            self.search_service.create_property({
                "title": "Bad", "category": "industrial",
                "location": "Leeds", "price": 999, "bedrooms": 0
            })


class TestFavourites(unittest.TestCase):
    """Unit tests for FR-8 (Favourites)."""

    def setUp(self):
        self.user = UserFactory.create_user("user", "fav@homefinder.com", "pass")

    def test_add_favourite(self):
        """TC-U11: User can add a property to favourites (FR-8)."""
        self.user.add_favourite(1)
        self.assertIn(1, self.user.favourites)

    def test_remove_favourite(self):
        """TC-U12: User can remove a property from favourites (FR-8)."""
        self.user.add_favourite(1)
        self.user.remove_favourite(1)
        self.assertNotIn(1, self.user.favourites)

    def test_duplicate_favourite_not_added(self):
        """TC-U13: Adding the same property twice does not duplicate it."""
        self.user.add_favourite(1)
        self.user.add_favourite(1)
        self.assertEqual(self.user.favourites.count(1), 1)


class TestUserFactory(unittest.TestCase):
    """Unit tests for the Factory Pattern (FR-13)."""

    def test_create_registered_user(self):
        from homefinder import RegisteredUser
        user = UserFactory.create_user("user", "u@test.com", "pass")
        self.assertIsInstance(user, RegisteredUser)

    def test_create_admin(self):
        from homefinder import Admin
        admin = UserFactory.create_user("admin", "admin@test.com", "pass")
        self.assertIsInstance(admin, Admin)

    def test_create_supervisor(self):
        from homefinder import Supervisor
        sup = UserFactory.create_user("supervisor", "sup@test.com", "pass")
        self.assertIsInstance(sup, Supervisor)

    def test_invalid_role_raises_error(self):
        with self.assertRaises(ValueError):
            UserFactory.create_user("hacker", "x@test.com", "pass")


class TestObserverPattern(unittest.TestCase):
    """Unit tests for the Observer Pattern (FR-12)."""

    def test_observer_notified_on_availability_change(self):
        """TC-U14: Subscriber is notified when property availability changes (FR-12)."""
        notifier = EmailNotificationService("notify@test.com")
        prop = Property(99, "Test House", "residential", "Bristol", 1500, 3, [])
        prop.subscribe(notifier)
        prop.set_availability(False)
        self.assertEqual(len(notifier.notifications), 1)
        self.assertIn("no longer available", notifier.notifications[0]["message"])

    def test_unsubscribed_observer_not_notified(self):
        """TC-U15: Unsubscribed observer does not receive notifications."""
        notifier = EmailNotificationService("unsub@test.com")
        prop = Property(100, "Another House", "rental", "Leeds", 800, 2, [])
        prop.subscribe(notifier)
        prop.unsubscribe(notifier)
        prop.set_availability(True)
        self.assertEqual(len(notifier.notifications), 0)


# =============================================================================
# INTEGRATION TESTS
# =============================================================================

class TestLoginToInquiryFlow(unittest.TestCase):
    """
    Integration Test 1: Full user journey from login to inquiry submission.
    Tests FR-1, FR-2, FR-5, FR-10, FR-11 working together.
    This is the most critical integration test as it covers the primary
    user journey and validates that AuthService, PropertySearchService,
    and InquiryService interact correctly end to end.
    """

    def setUp(self):
        self.auth = AuthService()
        self.search = PropertySearchService()
        self.email_svc = ConfirmationEmailService()
        self.inquiry_svc = InquiryService(self.email_svc)

        # Register user and create a listing
        self.user = self.auth.register("user", "buyer@homefinder.com", "Password1")
        self.prop_id = self.search.create_property({
            "title": "Riverside Apartment", "category": "residential",
            "location": "Bristol", "price": 1800, "bedrooms": 2, "amenities": ["gym"]
        })

    def test_full_login_and_inquiry_flow(self):
        """
        TC-I1: User registers, logs in via 2FA, searches, and submits inquiry.
        Verifies the end-to-end flow across all services.
        """
        # Step 1: Initiate login
        result = self.auth.initiate_login("buyer@homefinder.com", "Password1")
        self.assertTrue(result)

        # Step 2: Complete 2FA
        token = self.auth._pending_2fa["buyer@homefinder.com"]["token"]
        session = self.auth.complete_login("buyer@homefinder.com", token)
        self.assertIsNotNone(session)
        self.assertTrue(self.user.session_active)

        # Step 3: Search for a property
        results = self.search.search(category="residential", location="Bristol")
        self.assertEqual(len(results), 1)

        # Step 4: Submit inquiry
        inquiry = self.inquiry_svc.make_inquiry(self.user, self.prop_id, "Is parking included?")
        self.assertEqual(inquiry["property_id"], self.prop_id)
        self.assertEqual(len(self.inquiry_svc.inquiries), 1)

        # Step 5: Verify activity logged
        activity_actions = [e["action"] for e in self.user.activity_log]
        self.assertTrue(any("inquiry" in a.lower() for a in activity_actions))


class TestAdminListingAndObserverNotification(unittest.TestCase):
    """
    Integration Test 2: Admin updates a listing; subscribed users are notified.
    Tests FR-15 (Admin updates), FR-12 (Notifications), Observer Pattern,
    and Factory Pattern working together across services.
    This is critical as it validates that the Observer and Factory patterns
    integrate correctly with the property and admin management services.
    """

    def setUp(self):
        self.search = PropertySearchService()
        self.auth = AuthService()

    def test_admin_update_triggers_observer_notification(self):
        """
        TC-I2: Admin updates a property listing; subscribed user receives notification.
        """
        # Step 1: Admin creates a listing
        admin = self.auth.register("admin", "admin@homefinder.com", "AdminPass")
        prop_id = admin.add_listing(self.search, {
            "title": "Garden Cottage", "category": "residential",
            "location": "Oxford", "price": 2200, "bedrooms": 3, "amenities": ["garden"]
        })

        # Step 2: User subscribes to property notifications
        notifier = EmailNotificationService("interested@homefinder.com")
        self.search.properties[prop_id].subscribe(notifier)

        # Step 3: Admin updates the listing
        admin.update_listing(self.search, prop_id, {"price": 2000})

        # Step 4: Verify notification was sent to subscriber
        self.assertEqual(len(notifier.notifications), 1)
        self.assertIn("updated", notifier.notifications[0]["message"])

        # Step 5: Verify admin activity was logged
        activity_actions = [e["action"] for e in admin.activity_log]
        self.assertTrue(any("Updated" in a for a in activity_actions))


if __name__ == "__main__":
    unittest.main(verbosity=2)
