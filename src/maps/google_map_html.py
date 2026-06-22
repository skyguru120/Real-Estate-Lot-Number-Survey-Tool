"""Generate HTML for the embedded Google Maps coordinate picker."""

DEFAULT_LAT = 35.681406
DEFAULT_LNG = 139.767132


def build_map_html(
    api_key: str,
    lat: float = DEFAULT_LAT,
    lng: float = DEFAULT_LNG,
    coordinate_port: int = 0,
) -> str:
    if not api_key:
        return _build_missing_key_html()

    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <style>
    html, body {{
      height: 100%;
      margin: 0;
      padding: 0;
      overflow: hidden;
      font-family: "Segoe UI", sans-serif;
    }}
    #wrap {{
      position: relative;
      height: 100%;
      width: 100%;
    }}
    #map {{
      height: 100%;
      width: 100%;
    }}
    #click-layer {{
      position: absolute;
      inset: 0;
      z-index: 9;
      cursor: crosshair;
      background: transparent;
      touch-action: none;
      user-select: none;
      pointer-events: none;
    }}
    #click-layer.active {{
      pointer-events: auto;
    }}
    #pick-toggle {{
      position: absolute;
      top: 10px;
      right: 56px;
      z-index: 12;
      border: 0;
      border-radius: 6px;
      background: #ffffff;
      color: #1f2937;
      padding: 8px 10px;
      font-size: 12px;
      font-weight: 600;
      box-shadow: 0 1px 4px rgba(0,0,0,0.3);
      cursor: pointer;
    }}
    #pick-toggle.active {{
      background: #2563eb;
      color: #ffffff;
    }}
    #coords {{
      position: absolute;
      left: 8px;
      bottom: 8px;
      z-index: 11;
      background: rgba(255,255,255,0.92);
      padding: 6px 10px;
      border-radius: 6px;
      font-size: 12px;
      box-shadow: 0 1px 4px rgba(0,0,0,0.2);
    }}
    #diagnostic {{
      position: absolute;
      left: 8px;
      top: 8px;
      z-index: 12;
      background: rgba(15, 23, 42, 0.90);
      color: #f8fafc;
      padding: 6px 10px;
      border-radius: 6px;
      font-size: 12px;
      box-shadow: 0 1px 4px rgba(0,0,0,0.25);
      pointer-events: none;
    }}
    #click-debug {{
      display: none;
      position: absolute;
      right: 8px;
      bottom: 8px;
      z-index: 12;
      background: rgba(17, 24, 39, 0.94);
      color: #f8fafc;
      padding: 8px 10px;
      border-radius: 8px;
      font-size: 12px;
      box-shadow: 0 1px 6px rgba(0,0,0,0.28);
      pointer-events: none;
    }}
    #map-error {{
      display: none;
      position: absolute;
      top: 12px;
      left: 50%;
      transform: translateX(-50%);
      z-index: 20;
      align-items: center;
      justify-content: center;
      max-width: 620px;
      width: calc(100% - 32px);
      background: transparent;
      color: #e5e7eb;
      text-align: center;
      padding: 0;
      box-sizing: border-box;
      pointer-events: none;
    }}
    #map-error .box {{
      max-width: 560px;
      border: 1px solid #334155;
      border-radius: 14px;
      background: #111827;
      padding: 14px 18px;
      box-shadow: 0 18px 50px rgba(0,0,0,0.35);
    }}
    #map-error h2 {{
      margin: 0 0 12px;
      color: #f8fafc;
      font-size: 16px;
    }}
    #map-error p {{
      margin: 5px 0;
      color: #cbd5e1;
      line-height: 1.6;
      font-size: 12px;
    }}
    #map-error code {{
      background: #020617;
      color: #93c5fd;
      border-radius: 4px;
      padding: 2px 6px;
    }}
  </style>
  <script>
    window.INIT_LAT = {lat};
    window.INIT_LNG = {lng};
    window.COORD_RECEIVER_PORT = {coordinate_port};
    window.alert = function(message) {{
      showMapError(
        "Google Maps API設定の警告",
        [
          String(message || "Google Maps API設定を確認してください。"),
          "この警告はクリック操作をブロックしません。座標取得は続行できます。"
        ]
      );
    }};
    window.gm_authFailure = function() {{
      showMapError(
        "Google Maps APIキーを確認してください",
        [
          "Google Cloud Consoleで <code>Maps JavaScript API</code> を有効化してください。",
          "Google Cloudの請求先アカウント（Billing）を有効化してください。",
          "APIキーのアプリケーション制限は、まず <code>なし</code> にして動作確認してください。",
          "API制限を使う場合は <code>Maps JavaScript API</code> を許可してください。"
        ]
      );
    }};
  </script>
</head>
<body>
  <div id="wrap">
    <div id="map"></div>
    <div id="click-layer" title="クリックして座標を取得"></div>
    <button id="pick-toggle" type="button">座標選択</button>
    <div id="diagnostic">Google Maps loading...</div>
    <div id="coords">緯度: --, 経度: --</div>
    <div id="click-debug"></div>
    <div id="map-error"><div class="box"></div></div>
  </div>
  <script>
    let map = null;
    let marker = null;
    let projectionOverlay = null;
    let suppressReport = false;
    let reportTimer = null;
    window.LAST_DOM_CLICK_AT = 0;
    window.SELECTED_LAT = window.INIT_LAT;
    window.SELECTED_LNG = window.INIT_LNG;
    window.COORD_UPDATED_AT = 0;

    function initMap() {{
      const start = {{ lat: window.INIT_LAT, lng: window.INIT_LNG }};
      map = new google.maps.Map(document.getElementById("map"), {{
        center: start,
        zoom: 18,
        mapTypeId: "hybrid",
        gestureHandling: "greedy",
        scrollwheel: true,
        clickableIcons: false,
        streetViewControl: false,
        fullscreenControl: true,
        mapTypeControl: true,
      }});

      marker = new google.maps.Marker({{
        position: start,
        map: map,
        draggable: true,
        animation: google.maps.Animation.DROP,
        title: "対象地（ドラッグで移動）",
      }});

      projectionOverlay = new google.maps.OverlayView();
      projectionOverlay.onAdd = function() {{}};
      projectionOverlay.draw = function() {{}};
      projectionOverlay.onRemove = function() {{}};
      projectionOverlay.setMap(map);

      marker.addListener("drag", () => {{
        scheduleReport(marker.getPosition());
      }});
      marker.addListener("dragend", () => {{
        scheduleReport(marker.getPosition(), true);
      }});

      map.addListener("click", (event) => {{
        if (Date.now() - window.LAST_DOM_CLICK_AT < 120) return;
        selectLatLng(event.latLng);
      }});

      installClickLayerCapture();

      updateCoordsLabel(start.lat, start.lng);
      updateDiagnostic("Google Maps ready. Click map to test coordinates.");
      scheduleReport(start, true);
    }}

    function installClickLayerCapture() {{
      const clickLayer = document.getElementById("click-layer");
      const pickToggle = document.getElementById("pick-toggle");
      if (!clickLayer) return;
      let dragStart = null;
      let lastDragPoint = null;

      if (pickToggle) {{
        pickToggle.addEventListener("click", () => {{
          const isActive = clickLayer.classList.toggle("active");
          pickToggle.classList.toggle("active", isActive);
          pickToggle.textContent = isActive ? "通常操作に戻る" : "座標選択";
        }});
      }}

      clickLayer.addEventListener("pointerdown", (event) => {{
        if (event.button !== 0) return;
        clickLayer.setPointerCapture(event.pointerId);
        dragStart = {{ x: event.clientX, y: event.clientY }};
        lastDragPoint = dragStart;
        clickLayer.style.cursor = "grabbing";
      }});

      clickLayer.addEventListener("pointermove", (event) => {{
        if (!dragStart || !lastDragPoint || !map) return;
        const dx = event.clientX - lastDragPoint.x;
        const dy = event.clientY - lastDragPoint.y;
        if (Math.abs(dx) > 0 || Math.abs(dy) > 0) {{
          map.panBy(-dx, -dy);
          lastDragPoint = {{ x: event.clientX, y: event.clientY }};
        }}
      }});

      clickLayer.addEventListener("pointerup", (event) => {{
        if (!dragStart) return;
        const moved = Math.hypot(event.clientX - dragStart.x, event.clientY - dragStart.y);
        clickLayer.releasePointerCapture(event.pointerId);
        clickLayer.style.cursor = "crosshair";
        if (moved < 6) {{
          const latLng = latLngFromClickEvent(event);
          if (latLng) {{
            window.LAST_DOM_CLICK_AT = Date.now();
            selectLatLng(latLng);
          }}
        }}
        dragStart = null;
        lastDragPoint = null;
      }});

      clickLayer.addEventListener("pointercancel", (event) => {{
        if (dragStart) {{
          clickLayer.releasePointerCapture(event.pointerId);
        }}
        clickLayer.style.cursor = "crosshair";
        dragStart = null;
        lastDragPoint = null;
      }});

      clickLayer.addEventListener("wheel", (event) => {{
        event.preventDefault();
        zoomMapFromWheel(event);
      }}, {{ passive: false }});
    }}

    function zoomMapFromWheel(event) {{
      if (!map) return;
      const currentZoom = map.getZoom() || 18;
      const direction = event.deltaY < 0 ? 1 : -1;
      const nextZoom = Math.max(3, Math.min(22, currentZoom + direction));
      const latLng = latLngFromClickEvent(event);
      if (latLng) {{
        map.setCenter(latLng);
      }}
      map.setZoom(nextZoom);
    }}

    function latLngFromClickEvent(event) {{
      if (!projectionOverlay) return null;
      const projection = projectionOverlay.getProjection();
      if (!projection) return null;
      const rect = document.getElementById("map").getBoundingClientRect();
      const point = new google.maps.Point(
        event.clientX - rect.left,
        event.clientY - rect.top
      );
      return projection.fromContainerPixelToLatLng(point);
    }}

    function selectLatLng(latLng) {{
      if (!latLng) return;
      marker.setPosition(latLng);
      scheduleReport(latLng, true);
      showClickDebug(latLng.lat(), latLng.lng());
    }}

    function showMapError(title, messages) {{
      const overlay = document.getElementById("map-error");
      const box = overlay ? overlay.querySelector(".box") : null;
      if (!overlay || !box) return;
      const body = messages.map((message) => "<p>" + message + "</p>").join("");
      box.innerHTML = "<h2>" + title + "</h2>" + body;
      overlay.style.display = "flex";
    }}

    function scheduleReport(latLng, immediate) {{
      if (suppressReport || !latLng) return;
      const lat = latLng.lat();
      const lng = latLng.lng();
      updateCoordsLabel(lat, lng);
      clearTimeout(reportTimer);
      const delay = immediate ? 0 : 80;
      reportTimer = setTimeout(() => reportCoords(lat, lng), delay);
    }}

    function updateCoordsLabel(lat, lng) {{
      const el = document.getElementById("coords");
      if (el) {{
        el.textContent = "緯度: " + lat.toFixed(8) + ", 経度: " + lng.toFixed(8);
      }}
    }}

    function updateDiagnostic(message) {{
      const el = document.getElementById("diagnostic");
      if (el) {{
        el.textContent = message;
      }}
    }}

    function showClickDebug(lat, lng) {{
      const el = document.getElementById("click-debug");
      if (!el) return;
      el.textContent = "Clicked: " + lat.toFixed(8) + ", " + lng.toFixed(8);
      updateDiagnostic("JavaScript received click: " + lat.toFixed(8) + ", " + lng.toFixed(8));
      el.style.display = "block";
      clearTimeout(window.CLICK_DEBUG_TIMER);
      window.CLICK_DEBUG_TIMER = setTimeout(() => {{
        el.style.display = "none";
      }}, 5000);
    }}

    function reportCoords(lat, lng) {{
      if (suppressReport) return;
      window.SELECTED_LAT = Number(lat);
      window.SELECTED_LNG = Number(lng);
      window.COORD_UPDATED_AT = Date.now();
      const coordHash = "lat=" + encodeURIComponent(window.SELECTED_LAT)
        + "&lng=" + encodeURIComponent(window.SELECTED_LNG)
        + "&t=" + encodeURIComponent(window.COORD_UPDATED_AT);
      sendCoordsToPython(window.SELECTED_LAT, window.SELECTED_LNG, window.COORD_UPDATED_AT);
      window.location.hash = coordHash;
      if (window.history && window.history.replaceState) {{
        window.history.replaceState(null, "", "#" + coordHash);
      }}
    }}

    function sendCoordsToPython(lat, lng, updatedAt) {{
      if (!window.COORD_RECEIVER_PORT) return;
      const beacon = new Image();
      beacon.src = "http://127.0.0.1:" + window.COORD_RECEIVER_PORT
        + "/coords?lat=" + encodeURIComponent(lat)
        + "&lng=" + encodeURIComponent(lng)
        + "&t=" + encodeURIComponent(updatedAt)
        + "&_=" + encodeURIComponent(Date.now());
    }}

    function setMapCenter(lat, lng) {{
      if (!map) return;
      suppressReport = true;
      const pos = {{ lat: Number(lat), lng: Number(lng) }};
      map.setCenter(pos);
      if (marker) {{
        marker.setPosition(pos);
      }}
      updateCoordsLabel(pos.lat, pos.lng);
      setTimeout(() => {{
        suppressReport = false;
        reportCoords(pos.lat, pos.lng);
      }}, 350);
    }}

    function getSelectedCoordinates() {{
      return JSON.stringify({{
        lat: window.SELECTED_LAT,
        lng: window.SELECTED_LNG,
        updatedAt: window.COORD_UPDATED_AT
      }});
    }}
  </script>
  <script
    src="https://maps.googleapis.com/maps/api/js?key={api_key}&callback=initMap"
    async defer
    onerror="showMapError('Google Mapsを読み込めません', ['ネットワーク接続、APIキー、またはGoogle Cloud設定を確認してください。'])"
  ></script>
</body>
</html>"""


def _build_missing_key_html() -> str:
    return """<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <style>
    body {
      font-family: "Segoe UI", sans-serif;
      display: flex;
      align-items: center;
      justify-content: center;
      height: 100vh;
      margin: 0;
      background: #0f172a;
      color: #e5e7eb;
      text-align: center;
      padding: 24px;
      box-sizing: border-box;
    }
    .box {
      max-width: 460px;
      background: #111827;
      border: 1px solid #334155;
      border-radius: 14px;
      padding: 24px;
      box-shadow: 0 18px 50px rgba(0,0,0,0.35);
    }
    h2 { margin-top: 0; font-size: 20px; color: #f8fafc; }
    p { font-size: 14px; line-height: 1.6; color: #cbd5e1; }
    code { background: #020617; color: #93c5fd; padding: 2px 6px; border-radius: 4px; }
  </style>
</head>
<body>
  <div class="box">
    <h2>Google Maps APIキーが未設定です</h2>
    <p>
      <code>.env</code> に <code>GOOGLE_MAPS_API_KEY</code> を設定して
      アプリを再起動してください。
    </p>
    <p>Google Cloud Console で Maps JavaScript API を有効化したキーを使用します。</p>
  </div>
</body>
</html>"""
