"""Rename entry box in UI."""

from tkinter import Canvas, Entry, Event, StringVar, Tk
from tkinter.font import Font
from typing import Literal

from image_viewer.constants import TEXT_RGB
from image_viewer.ui.base import UIElementBase

_ERROR_COLOR: str = "#E6505F"
_MAX_ENTRY_SIZE: int = 1024


def _validate_input(user_input: StringVar) -> None:
    text: str = user_input.get()
    if len(text) > _MAX_ENTRY_SIZE:
        user_input.set(text[:_MAX_ENTRY_SIZE])


class RenameEntry(Entry, UIElementBase):
    """Entry for use in a rename window."""

    __slots__ = ("_entry_text", "being_resized", "min_width", "text")

    def __init__(
        self, master: Tk, canvas: Canvas, canvas_id: int, font: Font, min_width: int
    ) -> None:
        UIElementBase.__init__(self, canvas_id)

        self._entry_text = StringVar()
        self._entry_text.trace_add(
            "write", lambda *_: _validate_input(self._entry_text)
        )

        Entry.__init__(
            self,
            master,
            font=font,
            bg=TEXT_RGB,
            disabledbackground=TEXT_RGB,
            fg="black",
            disabledforeground="black",
            borderwidth=0,
            width=min_width,
            textvariable=self._entry_text,
        )
        canvas.itemconfigure(self.id, state="hidden", window=self)

        self.being_resized: bool = False
        self.min_width: int = min_width

        # ensure ctrl+c is processed outside of this program
        self.bind("<Control-c>", lambda _: self.update(), True)
        self.bind("<ButtonPress-1>", self._start_resize)
        self.bind("<ButtonRelease-1>", self._stop_resize)
        self.bind("<Motion>", lambda e: self._resize(canvas, e.x))

    def mouse_can_resize(self, x_position: int) -> bool:
        """Returns True if x position on right edge of entry where user can resize."""
        width: int = self.cget("width")
        grabbable_x_width: int = self.min_width // 35

        return x_position >= width - grabbable_x_width

    def _start_resize(self, event: Event) -> None:
        """Starts resize if cursor is in the correct spot."""
        self.being_resized = self.mouse_can_resize(event.x)

    def _stop_resize(self, _: Event) -> None:
        """Re-allows input when resize event ends."""
        self.configure(state="normal")
        self.being_resized = False

    def _resize(self, canvas: Canvas, new_width: int) -> None:
        """Handles dragging to resize rename window."""
        if self.being_resized:
            self.configure(state="disabled")
            max_width: int = self.min_width << 1
            if self.min_width <= new_width <= max_width:
                self.configure(width=new_width)
                canvas.itemconfig(self.id, width=new_width)
        else:
            cursor: Literal["sb_h_double_arrow", ""] = (
                "sb_h_double_arrow" if self.mouse_can_resize(new_width) else ""
            )
            self.configure(cursor=cursor)

    def error_flash(self) -> None:
        """Makes Entry flash red."""
        self.configure(bg=_ERROR_COLOR)
        self.after(400, lambda: self.configure(bg=TEXT_RGB))
