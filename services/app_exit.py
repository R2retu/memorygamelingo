"""Close the application for real, on every platform.

Why this exists
---------------
``page.window.close()`` does NOT close the app on Android: the mobile
client has no window to close, so the call is silently ignored and the
user stays in the app. That is why both Exit buttons seemed dead even
though the results EXIT handler correctly awaited the call (the
headless test only proved the method was *called*, not that Android
actually left the app).

What we do instead
------------------
* Android / iOS: end the process with ``os._exit(0)``. ``sys.exit()``
  is NOT enough: it only raises SystemExit in the event-loop thread,
  which does not stop the app. ``os._exit()`` terminates the process
  immediately, which is what makes the activity go away on mobile.
  We first try ``window.close()`` too (harmless no-op on mobile) and
  wait a beat so the tap ripple paints.
* Desktop / web: ask the window to close. ``os._exit()`` must never
  run here: in web mode the same code serves Cloud Run, and killing
  the process would kill the server.
"""

import asyncio
import os

import flet as ft


async def exit_app(page: ft.Page) -> None:
    platform = None
    try:
        platform = getattr(page, "platform", None)
    except Exception:
        platform = None

    p = str(platform).lower() if platform is not None else ""
    is_mobile = (
        platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
        or "android" in p
        or "ios" in p
    )

    if is_mobile:
        try:
            await page.window.close()
        except Exception:
            pass
        # Let the tap ripple paint, then end the process for real.
        await asyncio.sleep(0.15)
        os._exit(0)
        return

    try:
        await page.window.close()
    except Exception:
        pass
