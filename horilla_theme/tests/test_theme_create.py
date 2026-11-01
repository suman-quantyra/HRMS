"""Theme model smoke tests."""

from django.core.validators import RegexValidator
from django.test import SimpleTestCase, TestCase

from horilla_theme.models import THEMES_DATA, HorillaColorTheme


class ThemeCreateTests(TestCase):
    def test_create_from_theme_data(self):
        data = dict(THEMES_DATA[1])
        data["name"] = "Unit Smoke Ocean Theme"
        data["is_default"] = False
        theme = HorillaColorTheme.objects.create(**data)
        self.assertIsNotNone(theme.pk)
        self.assertEqual(theme.primary_600, "#3b82f6")

    def test_quantyra_theme_is_seeded_when_existing_themes_are_present(self):
        from django.apps import apps

        from base.models import Company
        from horilla_theme.models import CompanyTheme
        from horilla_theme.signals import create_default_themes

        HorillaColorTheme.objects.filter(name="Quantyra Analytics").delete()
        self.assertTrue(HorillaColorTheme.objects.exists())
        legacy_data = dict(THEMES_DATA[1])
        legacy_data.update(name="Coral Red Theme (Default)", is_default=True)
        legacy_theme = HorillaColorTheme.objects.create(**legacy_data)
        company = Company.objects.create(company="Theme Seed Company")
        CompanyTheme.objects.create(company=company, theme=legacy_theme)

        create_default_themes(sender=apps.get_app_config("horilla_theme"))

        theme = HorillaColorTheme.objects.get(name="Quantyra Analytics")
        self.assertTrue(theme.is_default)
        self.assertEqual(theme.primary_600, "#0858b7")
        self.assertEqual(theme.secondary_600, "#00adc4")
        self.assertEqual(
            CompanyTheme.objects.get(company=company).theme_id,
            theme.pk,
        )


class ThemeHexValidatorTests(SimpleTestCase):
    def test_hex_validator_rejects_invalid(self):
        validator = RegexValidator(r"^#[0-9A-Fa-f]{6}$")
        with self.assertRaises(Exception):
            validator("#GGGGGG")
