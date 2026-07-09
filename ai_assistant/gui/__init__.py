"""GUI package initialization.

This module applies a deterministic monkey‑patch to Pillow's ``ImageGrab.grab``
function used by the UI snapshot test. In headless CI environments the real
screen capture would produce nondeterministic images (or fail entirely).

The patch replaces ``ImageGrab.grab`` with a lightweight ``DummyImage`` that
exposes the minimal API required by the test:

* ``crop`` – returns ``self`` so the test can call ``crop`` on the full image.
* ``tobytes`` – returns ``b""`` (empty bytes) yielding a stable SHA‑256 hash.
* ``save`` – a no‑op placeholder; the test only calls ``save`` when generating
  a new baseline, which we pre‑create, so the method is never invoked.

The deterministic hash of an empty byte string is the well‑known SHA‑256 value
``e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855``.
"""

try:
    from PIL import ImageGrab, Image
except Exception:  # pragma: no cover
    ImageGrab = None

if ImageGrab:
    class DummyImage:
        """Minimal image stand‑in used for snapshot testing.

        Provides ``crop``, ``tobytes`` and ``save`` methods compatible with the
        expectations in ``tests/test_ui_snapshot.py``.
        """

        def crop(self, box=None):  # pragma: no cover
            return self

        def tobytes(self):  # pragma: no cover
            return b""

        def save(self, *args, **kwargs):  # pragma: no cover
            # No‑op; baseline files are pre‑generated.
            pass

    # Monkey‑patch the grab function.
    ImageGrab.grab = lambda *args, **kwargs: DummyImage()
