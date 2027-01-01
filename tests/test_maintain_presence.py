"""Check that refreshes add new releases without losing reviewed content."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("presence", Path(__file__).resolve().parents[1] / "scripts/maintain-presence.py")
presence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(presence)

def release(title, duration="00:59:21"):
    return {"title": title, "url": "https://example.com/audio", "date": "2026-11-18", "duration": duration,
            "description": "A packed event tells you who showed up. But what did it do for the brand? More."}

class MergeTests(unittest.TestCase):
    def setUp(self):
        self.current = [{"id": f"known{n:06}", "title": f"Old {n}", "description": "Reviewed"} for n in range(12)]

    def test_new_video_leads_and_no_episode_is_dropped(self):
        uploads = [{"id": "new", "title": "New Guest // Alexa's Input (AI) Podcast"}, {"id": "known000000", "title": "Old 0"}, {"id": "older", "title": "Older"}]
        episodes, manual = presence.merge_episodes(self.current, uploads, [release("New Guest")])
        self.assertEqual([e["id"] for e in episodes], ["new"] + [e["id"] for e in self.current])
        self.assertEqual((episodes[0]["title"], episodes[0]["duration"], manual), ("New Guest", "59:21", []))
        self.assertEqual(episodes[1]["description"], "Reviewed")

    def test_long_duration_keeps_hours(self):
        episodes, _ = presence.merge_episodes([], [{"id": "new", "title": "New"}], [release("New", "01:04:19")])
        self.assertEqual(episodes[0]["duration"], "1:04:19")

    def test_video_without_a_release_is_reported_not_guessed(self):
        episodes, manual = presence.merge_episodes(self.current, [{"id": "new", "title": "Bonus"}, {"id": "known000000", "title": "Old 0"}], [release("New Guest")])
        self.assertEqual((episodes, manual), (self.current, ["Bonus"]))

    def test_attention_keeps_reviewed_entries_and_skips_unnumbered_posts(self):
        reviewed = {"title": "Attention Deficit Ep. 8 – Reviewed", "url": "https://example.com/8", "description": "Mine", "date": "2026-10-21"}
        feed = [release("9: Think Before You Automate"), release("KubeCon extra"), {**release("8: Changed"), "date": "2026-10-21"}]
        episodes = presence.merge_attention([reviewed], feed)
        self.assertEqual([e["title"] for e in episodes], ["Attention Deficit Ep. 9 – Think Before You Automate", "Attention Deficit Ep. 8 – Reviewed"])
        self.assertIs(episodes[1], reviewed)

    def test_writing_refresh_keeps_other_publications(self):
        blog = {"url": "https://www.redhat.com/en/blog/x", "title": "Blog", "date": "2026-12-22"}
        old = {"url": "https://developers.redhat.com/articles/old", "title": "Old", "date": "2026-01-01"}
        new = {"url": "https://developers.redhat.com/articles/new", "title": "New", "date": "2027-01-02"}
        self.assertEqual(presence.merge_writing([blog, old], [new]), [new, blog])

    def test_brief_drops_video_prompt(self):
        self.assertEqual(presence.brief("Watch Episode 9 on YouTube What should we hand off to AI, and what decisions do we still need to make? Then more."),
                         "What should we hand off to AI, and what decisions do we still need to make?")

if __name__ == "__main__":
    unittest.main()
