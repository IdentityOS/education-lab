"""Real pinned SDK, sequential stale-checkpoint rejection; not multiwriter CAS."""
import importlib.metadata
import json
import tempfile
import unittest
from pathlib import Path

from learner_engine import Learner
from native_identity_bridge import IdentityPopulation, PIN


class NativeStaleTests(unittest.TestCase):
    def test_stale_write_preserves_committed_state_and_sibling(self):
        distribution = importlib.metadata.distribution("identityos")
        self.assertEqual(distribution.version, "2.1.0")
        source = json.loads(distribution.read_text("direct_url.json"))
        self.assertEqual(source["vcs_info"]["commit_id"], PIN)
        with tempfile.TemporaryDirectory(prefix="iel-stale-") as directory:
            root = Path(directory) / "store"
            pop = IdentityPopulation(root, "a" * 64, create=True)
            identity = pop.create(42)
            sibling = pop.fork(identity)
            original = pop.load(identity).checkpoint()
            first = Learner.restore(original)
            first.observe(1, (1, 100, 0, 1))
            pop.commit(identity, first, expected_checkpoint=original)
            committed = first.checkpoint()
            # Same seed and monotonically increasing n: otherwise valid transition.
            delayed = Learner.restore(original)
            delayed.observe(1, (0, 200, 1, 2))
            delayed.observe(1, (1, 100, 0, 1))
            reopened = IdentityPopulation(root, "a" * 64)
            with self.assertRaisesRegex(ValueError, "^stale checkpoint$"):
                reopened.commit(identity, delayed, expected_checkpoint=original)
            self.assertEqual(reopened.load(identity).checkpoint(), committed)
            self.assertEqual(reopened.load(sibling).checkpoint(), original)
            # Identical proposed state succeeds with the current expected checkpoint.
            reopened.commit(identity, delayed, expected_checkpoint=committed)
            self.assertEqual(reopened.load(identity).checkpoint(), delayed.checkpoint())
            self.assertEqual(reopened.load(sibling).checkpoint(), original)


if __name__ == "__main__":
    unittest.main()
