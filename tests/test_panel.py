"""Static tests for the en/pt-BR catalogs and their Panel.qml bindings.

Run: python3 -B tests/test_panel.py
"""

import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QML = open(os.path.join(ROOT, "Panel.qml"), encoding="utf-8").read()


class Catalogs(unittest.TestCase):
    def load(self, code):
        path = os.path.join(ROOT, "i18n", f"{code}.json")
        self.assertTrue(os.path.isfile(path), f"missing {path}")
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def test_pt_br_matches_english_keys(self):
        en = self.load("en")
        pt_br = self.load("pt-BR")
        self.assertEqual(set(pt_br), set(en))
        for key, english_value in en.items():
            value = pt_br[key]
            # A plural entry flattened to a string would still pass a loose
            # check, but `strings.tn` would no longer find its forms.
            self.assertIs(type(value), type(english_value), key)
            if isinstance(english_value, dict):
                self.assertEqual(set(value), set(english_value), key)
                for form, text in value.items():
                    self.assertIsInstance(text, str, f"{key}.{form}")
                    self.assertTrue(text, f"{key}.{form}")
            else:
                self.assertIsInstance(value, str, key)
                self.assertTrue(value, key)

    def test_catalogs_have_plural_forms(self):
        for code in ("en", "pt-BR"):
            catalog = self.load(code)
            for unit in ("day", "hour", "minute"):
                key = f"uptime.{unit}"
                self.assertEqual(set(catalog[key]), {"one", "other"}, key)


class PanelBindings(unittest.TestCase):
    def test_panel_uses_each_translation_for_its_field(self):
        # A key appearing somewhere in Panel.qml is not enough: the title must
        # bind the title key, each action its own label, and so on.
        self.assertIn('tooltipText: strings.t("panel.title")', QML)
        self.assertIn('text: strings.t("panel.title")', QML)
        self.assertIn('strings.t("panel.uptime").arg(root.uptimeText)', QML)
        self.assertIn('strings.t("uptime.zeroMinutes")', QML)
        for unit in ("day", "hour", "minute"):
            self.assertIn(f'strings.tn("uptime.{unit}", {unit}s)', QML)
        for action in ("lock", "logout", "suspend", "hibernate", "reboot", "shutdown"):
            self.assertRegex(
                QML, rf'key: "{action}".*?label: strings\.t\("action\.{action}"\)'
            )
        self.assertIn('strings.t("confirm.message").arg(root.pendingAction.label)', QML)
        self.assertIn('strings.t("confirm.fallback")', QML)

    def test_uptime_reads_proc_uptime(self):
        self.assertIn("/proc/uptime", QML)
        self.assertIn("formatUptime(uptimeSeconds)", QML)
        self.assertNotIn("uptime -p", QML)

    def test_row_click_selects_by_index(self):
        # A JS array used as a Repeater model hands each delegate its own copy
        # of the item, so identity against root.actions fails and trigger()
        # rejects every click.
        self.assertIn("onClicked: root.trigger(root.actions[row.index])", QML)
        self.assertNotIn("root.trigger(row.modelData)", QML)

    def test_no_unaliased_color_reference(self):
        # The extra `qs.Commons as Commons` import is needed by Translations;
        # use the alias for Color as well so qs.Ui cannot shadow it.
        self.assertIn("import qs.Commons as Commons", QML)
        self.assertNotIn(": Color.", QML)


if __name__ == "__main__":
    unittest.main()
