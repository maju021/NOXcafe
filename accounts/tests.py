from django.test import TestCase
from django.contrib.auth import get_user_model


class UserModelTests(TestCase):
    def test_user_can_be_created_with_phone(self):
        user = get_user_model().objects.create_user(
            phone="09123456789", password="A-strong-test-password-2027"
        )
        self.assertEqual(user.phone, "09123456789")
        self.assertTrue(user.check_password("A-strong-test-password-2027"))
        self.assertFalse(user.is_staff)

    def test_superuser_flags_are_set(self):
        user = get_user_model().objects.create_superuser(
            phone="09123456780", password="A-strong-test-password-2027"
        )
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
