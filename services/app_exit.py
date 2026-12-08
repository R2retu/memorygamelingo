"""Close the application for real, on every platform.

Why this exists, and why the previous async version did NOT work
----------------------------------------------------------------
``page.window.close()`` is an *async* call that waits forever for the
client to answer: ``session.invoke_method(..., timeout=None)`` waits
indefinitely for a response, and on Android/iOS the Flet client's
``WindowService`` never registers a method listener at all
(``WindowService.init`` returns early when the platform is not
desktop — see flet 0.80.5 ``lib/src/services/window.dart``). Worse,
the client's ``Control.invokeMethod`` waits forever for a listener
that never appears (``lib/src/models/control.dart``: "If no
listeners, wait until one is added or timeout occurs" — and the
completer is never completed). So ``await page.window.close()``
hangs silently forever on mobile and the code after it — including
``os._exit(0)`` — never runs. That is why both Exit buttons looked
dead on the real device even though the headless test passed: the
test's fake window answered ``close()`` immediately, which the real
Android client never does.

What we do instead
------------------
* The close path is fully SYNCHRONOUS: no ``await`` anywhere, so
  nothing can hang waiting for the client.
* Mobile (Android/iOS) native app: schedule ``os._exit(0)`` with a
  short ``threading.Timer`` (0.15 s) so the tap ripple paints, then
  the process ends for real. ``sys.exit()`` is NOT enough: it only
  raises SystemExit in the event-loop thread.
* Desktop native app: ask the window to close (fire-and-forget task;
  the desktop client answers it). Never kill the process here.
* Web (``page.web``): ask the window to close as a best effort and
  NEVER kill the process — in web mode this code serves Cloud Run.
* Native app with unknown platform: fall back to ``os._exit(0)`` —
  killing the process closes the app on desktop too, while
  ``window.close()`` would hang forever on mobile.
"""

import asyncio
import os
import threading

import flet as ft


def _is_web(page) -> bool:
    try:
        return bool(getattr(page, "web", False))
    except Exception:
        return False


def _platform_str(page) -> str:
    try:
        platform = getattr(page, "platform", None)
    except Exception:
        return ""
    if platform is None:
        return ""
    if isinstance(platform, ft.PagePlatform):
        return platform.value
    return str(platform).lower()


def _close_window_best_effort(page) -> None:
    """Ask the window to close without ever blocking the caller.

    Fire-and-forget: if the client never answers (mobile/web), the
    task just hangs in the background and nothing else is affected.
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    try:
        loop.create_task(page.window.close())
    except Exception:
        pass


def exit_app(page: ft.Page) -> None:
    """Close the app. Synchronous: safe to call from an on_click handler."""
    if _is_web(page):
        _close_window_best_effort(page)
        return

    p = _platform_str(page)
    is_mobile = "android" in p or "ios" in p
    is_desktop = p in ("windows", "macos", "linux")

    if is_desktop:
        _close_window_best_effort(page)
        return

    # Mobile, or unknown platform in a native app: end the process.
    # window.close() is deliberately never called here: on mobile the
    # client never answers it and awaiting it would hang forever.
    threading.Timer(0.15, lambda: os._exit(0)).start()
