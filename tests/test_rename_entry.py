"""Tests for the RenameEntry class."""

from unittest.mock import patch

from image_viewer.constants import TEXT_RGB
from image_viewer.ui.canvas import CustomCanvas
from image_viewer.ui.rename_entry import _ERROR_COLOR, RenameEntry
from tests.utils.mocks import MockEvent


def test_error_flash(rename_entry: RenameEntry):
    """Should change color when error_flash called."""

    current_background: str
    # If we force no delay for testing, it should go back to white immediately
    with patch.object(rename_entry, "after", lambda _, callback: callback()):
        rename_entry.error_flash()
        current_background = rename_entry.config()["background"][4]  # ty: ignore[not-subscriptable]
        assert current_background == TEXT_RGB

    # If we disable the callback that error_flash normally calls after a delay,
    # it should be error color
    with patch.object(rename_entry, "after"):
        rename_entry.error_flash()
        current_background = rename_entry.config()["background"][4]  # ty: ignore[not-subscriptable]
        assert current_background == _ERROR_COLOR


def test_resize(rename_entry: RenameEntry, canvas: CustomCanvas):
    """Ensure correct behavior when user resizes the entry."""

    mock_event = MockEvent(x=250)

    with patch.object(RenameEntry, "cget", lambda *_: 250):
        rename_entry._start_resize(mock_event)
        assert rename_entry.being_resized

        rename_entry._resize(canvas, 251)

        config: dict | None = rename_entry.config()
        assert config is not None
        assert config["state"][4] == "disabled"
        assert config["width"][4] == 251

        rename_entry._stop_resize(mock_event)
        assert not rename_entry.being_resized

        config = rename_entry.config()
        assert config is not None
        assert config["state"][4] == "normal"


def test_resize_hover(rename_entry: RenameEntry, canvas: CustomCanvas):
    """Cursor should update when user can resize entry."""

    with patch.object(CustomCanvas, "itemconfig") as mock_itemconfig:
        with patch.object(RenameEntry, "cget", lambda *_: 250):
            # If able to resize, change cursor
            rename_entry._resize(canvas, 251)
            cursor = rename_entry.config()["cursor"][4]  # ty: ignore[not-subscriptable]
            assert cursor == "sb_h_double_arrow"

            # When the cursor is now far away, go back to normal
            rename_entry._resize(canvas, 1)
            cursor = rename_entry.config()["cursor"][4]  # ty: ignore[not-subscriptable]
            assert cursor == ""

        mock_itemconfig.assert_not_called()
