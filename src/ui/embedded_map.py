"""Embedded Google Maps panel using WebView2."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from queue import Empty, Queue
from threading import Thread
from typing import Callable, Optional
from urllib.parse import parse_qs, urlparse

import tkinter as tk

from src import config
from src.maps.google_map_html import build_map_html

try:
    from tkwebview2.tkwebview2 import WebView2, have_runtime
    from webview.platforms.edgechromium import EdgeChrome

    if not hasattr(EdgeChrome, "web_view"):
        EdgeChrome.web_view = property(lambda self: self.webview)
except Exception:  # pragma: no cover - import depends on Windows WebView2 runtime
    WebView2 = None
    have_runtime = None

DEFAULT_LAT = 35.681406
DEFAULT_LNG = 139.767132


def get_default_coordinates() -> tuple[float, float]:
    return DEFAULT_LAT, DEFAULT_LNG


class EmbeddedMapPanel(tk.Frame):
    """Interactive Google Maps browser embedded in the main window."""

    def __init__(
        self,
        parent: tk.Widget,
        on_position_changed: Callable[[float, float], None],
        **kwargs,
    ) -> None:
        super().__init__(parent, **kwargs)
        self.on_position_changed = on_position_changed
        self._syncing = False
        self._last_lat: Optional[float] = None
        self._last_lng: Optional[float] = None
        self._last_update_id: int = -1
        self._map_loaded = False
        self._script_dialog_handler = None
        self._coordinate_queue: Queue[tuple[float, float, int]] = Queue()
        self._coordinate_server: ThreadingHTTPServer | None = None
        self._coordinate_port = 0
        self.webview = None

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.web_container = tk.Frame(self, bg="#E8E8E8")
        self.web_container.grid(row=0, column=0, sticky="nsew")
        self.web_container.grid_rowconfigure(0, weight=1)
        self.web_container.grid_columnconfigure(0, weight=1)

        self._start_coordinate_receiver()
        self.bind("<Destroy>", self._on_destroy, add="+")
        self.after(100, self._build_webview)
        self._poll_browser_url()

    def _start_coordinate_receiver(self) -> None:
        panel = self

        class CoordinateHandler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                parsed = urlparse(self.path)
                if parsed.path != "/coords":
                    self.send_response(404)
                    self.end_headers()
                    return

                try:
                    query = parse_qs(parsed.query)
                    lat = float(query["lat"][0])
                    lng = float(query["lng"][0])
                    update_id = int(float(query.get("t", ["0"])[0]))
                except (TypeError, ValueError, KeyError, IndexError):
                    self.send_response(400)
                    self.end_headers()
                    return

                panel._coordinate_queue.put((lat, lng, update_id))
                self.send_response(204)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()

            def log_message(self, _format: str, *_args) -> None:
                return

        try:
            self._coordinate_server = ThreadingHTTPServer(("127.0.0.1", 0), CoordinateHandler)
            self._coordinate_port = int(self._coordinate_server.server_address[1])
            Thread(target=self._coordinate_server.serve_forever, daemon=True).start()
        except OSError:
            self._coordinate_server = None
            self._coordinate_port = 0

    def _on_destroy(self, event) -> None:
        if event.widget is not self or self._coordinate_server is None:
            return

        self._coordinate_server.shutdown()
        self._coordinate_server.server_close()
        self._coordinate_server = None

    def _build_webview(self) -> None:
        if WebView2 is None or have_runtime is None or not have_runtime():
            self._show_webview_error(
                "WebView2を利用できません。Microsoft Edge WebView2 Runtimeをインストールしてください。"
            )
            return

        try:
            self.update_idletasks()
            width = max(self.web_container.winfo_width(), 420)
            height = max(self.web_container.winfo_height(), 380)
            self.webview = WebView2(self.web_container, width, height)
            self.webview.grid(row=0, column=0, sticky="nsew")
            self.after(100, self._configure_webview_and_load_map)
        except Exception as exc:
            self._show_webview_error(f"Google Mapsを表示できませんでした: {exc}")

    def _configure_webview_and_load_map(self, attempts_left: int = 30) -> None:
        if self.webview is None:
            return

        core = getattr(self.webview, "core", None)
        if core is None:
            if attempts_left > 0:
                self.after(100, lambda: self._configure_webview_and_load_map(attempts_left - 1))
            else:
                self._load_initial_map()
            return

        try:
            core.Settings.AreDefaultScriptDialogsEnabled = False
        except Exception:
            pass

        try:
            self._script_dialog_handler = self._dismiss_script_dialog
            core.ScriptDialogOpening += self._script_dialog_handler
        except Exception:
            pass

        self._load_initial_map()

    def _dismiss_script_dialog(self, _sender, args) -> None:
        try:
            args.Accept()
        except Exception:
            pass

    def _load_initial_map(self) -> None:
        if self.webview is None:
            return
        if self._map_loaded:
            return

        self._map_loaded = True
        self.webview.load_html(
            build_map_html(
                config.GOOGLE_MAPS_API_KEY,
                DEFAULT_LAT,
                DEFAULT_LNG,
                self._coordinate_port,
            )
        )

    def _show_webview_error(self, message: str) -> None:
        tk.Label(
            self.web_container,
            text=message,
            wraplength=360,
            justify="center",
            bg="#FFFFFF",
            fg="#333333",
        ).grid(row=0, column=0, sticky="nsew", padx=12, pady=12)

    def _poll_browser_url(self) -> None:
        lat_lng = self._get_coordinates_from_queue() or self._get_coordinates_from_browser()
        if lat_lng is not None:
            self._apply_polled_coordinates(*lat_lng)
        self.after(250, self._poll_browser_url)

    def _get_coordinates_from_queue(self) -> tuple[float, float] | None:
        latest: tuple[float, float, int] | None = None
        while True:
            try:
                latest = self._coordinate_queue.get_nowait()
            except Empty:
                break

        if latest is None:
            return None

        lat, lng, update_id = latest
        if update_id == self._last_update_id:
            return None

        self._last_update_id = update_id
        return lat, lng

    def capture_coordinates_from_url(self, show_error: bool = True) -> None:
        if self.webview is None:
            return

        lat_lng = self._get_coordinates_from_browser()
        if lat_lng is None:
            return
        lat, lng = lat_lng

        if (
            self._last_lat is not None
            and self._last_lng is not None
            and abs(lat - self._last_lat) < 1e-7
            and abs(lng - self._last_lng) < 1e-7
        ):
            return

        self._last_lat, self._last_lng = lat, lng
        self.on_position_changed(lat, lng)

    def _apply_polled_coordinates(self, lat: float, lng: float) -> None:
        if (
            self._last_lat is not None
            and self._last_lng is not None
            and abs(lat - self._last_lat) < 1e-7
            and abs(lng - self._last_lng) < 1e-7
        ):
            return

        self._last_lat, self._last_lng = lat, lng
        self.on_position_changed(lat, lng)

    def _get_coordinates_from_browser(self) -> tuple[float, float] | None:
        if not config.GOOGLE_MAPS_API_KEY:
            return None
        return self._get_selected_coordinates_from_url()

    def _get_selected_coordinates_from_url(self) -> tuple[float, float] | None:
        if self.webview is None:
            return None

        try:
            current_url = self.webview.get_url() or ""
        except Exception:
            return None

        try:
            fragment = urlparse(current_url).fragment
            query = parse_qs(fragment)
            lat = float(query["lat"][0])
            lng = float(query["lng"][0])
            update_id = int(float(query.get("t", ["0"])[0]))
        except (TypeError, ValueError, KeyError, IndexError):
            return None

        if update_id == self._last_update_id:
            return None

        self._last_update_id = update_id
        return lat, lng

    def set_center(self, lat: float, lng: float, notify: bool = False) -> None:
        self._syncing = True
        try:
            self._last_lat, self._last_lng = lat, lng
            if self.webview is not None:
                if config.GOOGLE_MAPS_API_KEY:
                    self.webview.load_html(
                        build_map_html(
                            config.GOOGLE_MAPS_API_KEY,
                            lat,
                            lng,
                            self._coordinate_port,
                        )
                    )
            if notify:
                self.on_position_changed(lat, lng)
        finally:
            self._syncing = False
