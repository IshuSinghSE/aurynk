import unittest
import xml.etree.ElementTree as ET

from aurynk.utils.release_notes import release_notes_markup

# as written by the build: each translation follows its English line
DESCRIPTION = """<description>
  <p>Summary</p>
  <p xml:lang="tr">Özet</p>
  <p>Fixes</p>
  <ul>
    <li>First</li>
    <li xml:lang="tr">Birinci</li>
    <li>Second</li>
  </ul>
</description>"""


def notes(*languages):
    markup = release_notes_markup(ET.fromstring(DESCRIPTION), languages)
    root = ET.fromstring(f"<d>{markup}</d>")
    return markup, [e.text for e in root.iter() if e.tag in ("p", "li")]


class TestReleaseNotes(unittest.TestCase):
    def test_keeps_only_english_for_other_languages(self):
        markup, lines = notes("en_GB", "en", "C")
        self.assertEqual(lines, ["Summary", "Fixes", "First", "Second"])
        self.assertNotIn("lang", markup)

    def test_uses_the_translation_and_falls_back_per_line(self):
        markup, lines = notes("tr_TR", "tr", "C")
        self.assertEqual(lines, ["Özet", "Fixes", "Birinci", "Second"])
        self.assertNotIn("lang", markup)


if __name__ == "__main__":
    unittest.main()
