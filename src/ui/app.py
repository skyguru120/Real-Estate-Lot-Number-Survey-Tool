import csv

import os

import tkinter as tk

from tkinter import filedialog, messagebox

from typing import Optional



import customtkinter as ctk



from src import config

from src.history.repository import HistoryRepository

from src.maps.google_url import (

    GoogleMapsUrlError,

    build_google_maps_url,

    parse_google_maps_url,

)

from src.models import ChibanCandidate, PropertyRecord

from src.ui.embedded_map import EmbeddedMapPanel, get_default_coordinates

from src.word.generator import WordGeneratorError, generate_word_document

from src.zenrin.client import ZenrinApiError, ZenrinClient





class ChibanSurveyApp(ctk.CTk):

    def __init__(self) -> None:

        super().__init__()

        self.title("不動産 地番調査ツール")

        self.geometry("1440x900")

        self.minsize(1280, 760)

        ctk.set_appearance_mode("dark")

        ctk.set_default_color_theme("dark-blue")
        self.configure(fg_color="#0B1120")
        self.bind("<Escape>", lambda _event: self.attributes("-fullscreen", False))
        self.bind("<F11>", lambda _event: self._toggle_fullscreen())



        self.zenrin = ZenrinClient()

        self.history_repo = HistoryRepository()

        self.candidates: list[ChibanCandidate] = []

        self.selected_history_id: Optional[int] = None

        self._syncing_from_map = False

        self.map_panel: Optional[EmbeddedMapPanel] = None
        self.settings_window: Optional[ctk.CTkToplevel] = None
        self.zenrin_paused = False



        self._build_ui()

        self._refresh_history()

        self._update_mode_banner()
        self.after(100, lambda: self.attributes("-fullscreen", True))



    def _toggle_fullscreen(self) -> None:

        self._set_display_mode("Window" if bool(self.attributes("-fullscreen")) else "Full screen")



    def _set_display_mode(self, mode: str) -> None:

        if mode == "Full screen":

            self.attributes("-fullscreen", True)

        else:

            self.attributes("-fullscreen", False)

            self.geometry("1440x900")

        self.after(120, self._center_settings_window)



    def _open_settings(self) -> None:

        if self.settings_window is not None and self.settings_window.winfo_exists():

            self.settings_window.focus()

            return

        settings = ctk.CTkToplevel(self)

        self.settings_window = settings

        settings.title("設定")

        settings.geometry("360x220")

        settings.resizable(False, False)

        settings.configure(fg_color="#0B1120")

        settings.transient(self)

        settings.grab_set()
        settings.after(10, self._center_settings_window)

        card = ctk.CTkFrame(settings, fg_color="#111827", corner_radius=16)

        card.pack(fill="both", expand=True, padx=16, pady=16)

        ctk.CTkLabel(

            card,

            text="表示設定",

            font=ctk.CTkFont(size=18, weight="bold"),

            text_color="#F8FAFC",

        ).pack(anchor="w", padx=18, pady=(18, 4))

        ctk.CTkLabel(

            card,

            text="画面モードを選択してください。",

            font=ctk.CTkFont(size=12),

            text_color="#94A3B8",

        ).pack(anchor="w", padx=18, pady=(0, 14))

        selected_mode = "Full screen" if bool(self.attributes("-fullscreen")) else "Window"

        mode_selector = ctk.CTkSegmentedButton(

            card,

            values=["Full screen", "Window"],

            command=self._set_display_mode,

            selected_color="#2563EB",

            selected_hover_color="#1D4ED8",

            unselected_color="#1E293B",

            unselected_hover_color="#334155",

        )

        mode_selector.pack(fill="x", padx=18, pady=(0, 18))

        mode_selector.set(selected_mode)

        ctk.CTkButton(

            card,

            text="閉じる",

            height=32,

            fg_color="#334155",

            hover_color="#475569",

            command=settings.destroy,

        ).pack(fill="x", padx=18, pady=(0, 18))



    def _center_settings_window(self) -> None:

        if self.settings_window is None or not self.settings_window.winfo_exists():

            return

        self.update_idletasks()

        self.settings_window.update_idletasks()

        width = self.settings_window.winfo_width()

        height = self.settings_window.winfo_height()

        parent_x = self.winfo_rootx()

        parent_y = self.winfo_rooty()

        parent_width = self.winfo_width()

        parent_height = self.winfo_height()

        x = parent_x + max((parent_width - width) // 2, 0)

        y = parent_y + max((parent_height - height) // 2, 0)

        self.settings_window.geometry(f"{width}x{height}+{x}+{y}")



    def _close_app(self) -> None:

        self.destroy()



    def _build_ui(self) -> None:

        self.grid_columnconfigure(0, weight=7, minsize=860)

        self.grid_columnconfigure(1, weight=3, minsize=340)

        self.grid_rowconfigure(1, weight=9)

        self.grid_rowconfigure(2, weight=1)



        header_frame = ctk.CTkFrame(self, fg_color="#111827", corner_radius=12, height=46)

        header_frame.grid(row=0, column=0, columnspan=2, padx=10, pady=(8, 4), sticky="ew")

        header_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(

            header_frame,

            text="不動産 地番調査ツール",

            font=ctk.CTkFont(size=16, weight="bold"),

            text_color="#F8FAFC",

        ).grid(row=0, column=0, padx=(14, 10), pady=8, sticky="w")

        self.mode_banner = ctk.CTkLabel(

            header_frame,

            text="",

            fg_color="#1E293B",

            text_color="#FBBF24",

            corner_radius=6,

            height=28,

        )

        self.mode_banner.grid(row=0, column=1, padx=8, pady=8, sticky="ew")

        ctk.CTkButton(

            header_frame,

            text="設定",

            width=82,

            height=30,

            fg_color="#2563EB",

            hover_color="#1D4ED8",

            command=self._open_settings,

        ).grid(row=0, column=2, padx=(8, 6), pady=8)

        ctk.CTkButton(

            header_frame,

            text="閉じる",

            width=82,

            height=30,

            fg_color="#DC2626",

            hover_color="#B91C1C",

            command=self._close_app,

        ).grid(row=0, column=3, padx=(0, 10), pady=8)



        # --- Top-left: embedded map ---

        map_frame = ctk.CTkFrame(self, fg_color="#111827", corner_radius=12)

        map_frame.grid(row=1, column=0, padx=(10, 5), pady=(4, 5), sticky="nsew")

        map_frame.grid_rowconfigure(2, weight=1)

        map_frame.grid_columnconfigure(0, weight=1)



        ctk.CTkLabel(

            map_frame,

            text="地図（Google Maps）",

            font=ctk.CTkFont(size=16, weight="bold"),

        ).grid(row=0, column=0, padx=10, pady=(8, 0), sticky="w")



        ctk.CTkLabel(

            map_frame,

            text="クライアント共有マップを表示 / 地点を選択 → 座標は自動反映",

            font=ctk.CTkFont(size=11),

            text_color="#9CA3AF",

        ).grid(row=1, column=0, padx=10, pady=(0, 5), sticky="w")

        map_container = tk.Frame(map_frame, bg="#111827")

        map_container.grid(row=2, column=0, padx=8, pady=(0, 8), sticky="nsew")

        map_container.grid_rowconfigure(0, weight=1)

        map_container.grid_columnconfigure(0, weight=1)



        self.map_panel = EmbeddedMapPanel(map_container, self.on_map_coordinates_changed)

        self.map_panel.grid(row=0, column=0, sticky="nsew")



        # --- Right: input form ---

        form_outer = ctk.CTkFrame(self, fg_color="#111827", corner_radius=12)

        form_outer.grid(row=1, column=1, padx=(5, 10), pady=(4, 5), sticky="nsew")

        form_outer.grid_columnconfigure(0, weight=1)

        form_outer.grid_rowconfigure(0, weight=1)



        input_frame = ctk.CTkScrollableFrame(
            form_outer,
            label_text="調査入力",
            fg_color="#0F172A",
            scrollbar_button_color="#334155",
        )

        input_frame.grid(row=0, column=0, padx=6, pady=6, sticky="nsew")

        input_frame.grid_columnconfigure(1, weight=1)



        ctk.CTkLabel(input_frame, text="GoogleマップURL", font=ctk.CTkFont(size=11)).grid(

            row=0, column=0, padx=4, pady=4, sticky="w"

        )

        self.url_entry = ctk.CTkEntry(

            input_frame,
            placeholder_text="https://www.google.com/maps/...",
            fg_color="#111827",
            text_color="#F8FAFC",
            border_color="#475569",

        )

        self.url_entry.grid(row=0, column=1, padx=4, pady=4, sticky="ew")
        if config.CLIENT_GOOGLE_MAPS_URL:
            self.url_entry.insert(0, config.CLIENT_GOOGLE_MAPS_URL)

        ctk.CTkButton(input_frame, text="解析", width=80, command=self._on_parse_url).grid(

            row=0, column=2, padx=4, pady=4

        )



        ctk.CTkLabel(input_frame, text="緯度", font=ctk.CTkFont(size=11)).grid(row=1, column=0, padx=4, pady=4, sticky="w")

        self.lat_entry = ctk.CTkEntry(
            input_frame,
            placeholder_text="35.681406",
            fg_color="#111827",
            text_color="#F8FAFC",
            border_color="#475569",
        )

        self.lat_entry.grid(row=1, column=1, padx=4, pady=4, sticky="ew", columnspan=2)



        ctk.CTkLabel(input_frame, text="経度", font=ctk.CTkFont(size=11)).grid(row=2, column=0, padx=4, pady=4, sticky="w")

        self.lng_entry = ctk.CTkEntry(
            input_frame,
            placeholder_text="139.767132",
            fg_color="#111827",
            text_color="#F8FAFC",
            border_color="#475569",
        )

        self.lng_entry.grid(row=2, column=1, padx=4, pady=4, sticky="ew", columnspan=2)



        btn_frame = ctk.CTkFrame(input_frame, fg_color="transparent")

        btn_frame.grid(row=3, column=0, columnspan=3, padx=4, pady=4, sticky="ew")

        self.zenrin_confirm_button = ctk.CTkButton(
            btn_frame,
            text="ゼンリン確認",
            command=self._on_open_zenrin,
            state="normal",
            fg_color="#2563EB",
        )

        self.zenrin_confirm_button.pack(

            side="left", padx=(0, 4)

        )

        self.search_chiban_button = ctk.CTkButton(
            btn_frame,
            text="地番検索",
            command=self._on_search_chiban,
            state="normal",
            fg_color="#2563EB",
        )

        self.search_chiban_button.pack(

            side="left", padx=(0, 4)

        )



        ctk.CTkLabel(input_frame, text="地番候補", font=ctk.CTkFont(size=11)).grid(row=4, column=0, padx=4, pady=4, sticky="w")

        self.candidate_var = tk.StringVar()

        self.candidate_menu = ctk.CTkOptionMenu(

            input_frame,

            variable=self.candidate_var,

            values=["（検索してください）"],

            command=self._on_candidate_selected,

        )

        self.candidate_menu.grid(row=4, column=1, padx=4, pady=4, sticky="ew", columnspan=2)



        ctk.CTkLabel(input_frame, text="住所", font=ctk.CTkFont(size=11)).grid(row=5, column=0, padx=4, pady=4, sticky="w")

        self.address_entry = ctk.CTkEntry(

            input_frame, placeholder_text="住所を入力または候補から選択"

        )

        self.address_entry.grid(row=5, column=1, padx=4, pady=4, sticky="ew", columnspan=2)



        ctk.CTkLabel(input_frame, text="地番", font=ctk.CTkFont(size=11)).grid(row=6, column=0, padx=4, pady=4, sticky="w")

        self.chiban_entry = ctk.CTkEntry(

            input_frame, placeholder_text="地番を入力または候補から選択"

        )

        self.chiban_entry.grid(row=6, column=1, padx=4, pady=4, sticky="ew", columnspan=2)



        action_frame = ctk.CTkFrame(input_frame, fg_color="transparent")

        action_frame.grid(row=7, column=0, columnspan=3, padx=4, pady=4, sticky="ew")

        ctk.CTkButton(

            action_frame, text="Word生成", command=self._on_generate_word, fg_color="#28a745"

        ).pack(side="left", padx=(0, 4))

        ctk.CTkButton(action_frame, text="一括処理(CSV)", command=self._on_batch_csv).pack(

            side="left", padx=(0, 4)

        )

        ctk.CTkButton(action_frame, text="クリア", command=self._on_clear, fg_color="gray").pack(

            side="left"

        )



        # --- Bottom: history (full width) ---

        history_frame = ctk.CTkFrame(self, fg_color="#111827", corner_radius=12)

        history_frame.grid(row=2, column=0, columnspan=2, padx=10, pady=(0, 5), sticky="nsew")

        history_frame.grid_columnconfigure(0, weight=1)
        history_frame.grid_rowconfigure(1, weight=1)



        ctk.CTkLabel(

            history_frame, text="履歴一覧", font=ctk.CTkFont(size=12, weight="bold")

        ).grid(row=0, column=0, padx=8, pady=(5, 0), sticky="w")



        self.history_list = tk.Listbox(
            history_frame,
            height=3,
            font=("Segoe UI", 9),
            bg="#020617",
            fg="#E5E7EB",
            selectbackground="#2563EB",
            selectforeground="#FFFFFF",
            borderwidth=0,
            highlightthickness=0,
        )

        self.history_list.grid(row=1, column=0, padx=8, pady=3, sticky="nsew")

        self.history_list.bind("<<ListboxSelect>>", self._on_history_select)



        history_btn_frame = ctk.CTkFrame(history_frame, fg_color="transparent")

        history_btn_frame.grid(row=2, column=0, padx=8, pady=(0, 5), sticky="ew")

        ctk.CTkButton(history_btn_frame, text="ファイルを開く", command=self._on_open_word).pack(

            side="left", padx=(0, 4)

        )

        ctk.CTkButton(history_btn_frame, text="再読込", command=self._on_reload_history).pack(

            side="left", padx=(0, 4)

        )

        ctk.CTkButton(history_btn_frame, text="更新", command=self._refresh_history).pack(

            side="left"

        )



        self.status_label = ctk.CTkLabel(self, text="準備完了", anchor="w", height=24)

        self.status_label.grid(row=3, column=0, columnspan=2, padx=10, pady=(0, 6), sticky="ew")



    def _update_mode_banner(self) -> None:

        if self.zenrin_paused:

            self.mode_banner.configure(

                text="Google Maps API確認モード — ゼンリン機能は一時停止中です"

            )

            self.mode_banner.grid()

        elif self.zenrin.is_mock_mode:

            self.mode_banner.configure(

                text="デモモード — ゼンリンAPI未設定（.envに認証情報を設定すると本番APIに切り替わります）"

            )

            self.mode_banner.grid()

        else:

            self.mode_banner.grid_remove()



    def _set_status(self, message: str) -> None:

        self.status_label.configure(text=message)



    def get_map_coordinates_or_default(self) -> tuple[float, float]:

        lat_str = self.lat_entry.get().strip()

        lng_str = self.lng_entry.get().strip()

        if lat_str and lng_str:

            try:

                return float(lat_str), float(lng_str)

            except ValueError:

                pass

        return get_default_coordinates()



    def on_map_coordinates_changed(self, lat: float, lng: float) -> None:

        self.after(0, lambda: self._apply_map_coordinates(lat, lng))



    def _apply_map_coordinates(self, lat: float, lng: float) -> None:

        if self._syncing_from_map:

            return

        self._syncing_from_map = True

        try:

            self._write_coordinate_fields(lat, lng)

            self._set_status(f"地図クリックから座標を更新: {lat:.8f}, {lng:.8f}")

        finally:

            self._syncing_from_map = False



    def _write_coordinate_fields(self, lat: float, lng: float) -> None:

        self.lat_entry.delete(0, tk.END)

        self.lat_entry.insert(0, f"{lat:.8f}")

        self.lng_entry.delete(0, tk.END)

        self.lng_entry.insert(0, f"{lng:.8f}")

        google_url = build_google_maps_url(lat, lng)

        self.url_entry.delete(0, tk.END)

        self.url_entry.insert(0, google_url)



    def _sync_map_from_fields(self) -> None:

        if self._syncing_from_map or self.map_panel is None:

            return

        lat, lng = self.get_map_coordinates_or_default()

        self.map_panel.set_center(lat, lng, notify=False)



    def _get_coordinates(self) -> tuple[float, float]:

        lat_str = self.lat_entry.get().strip()

        lng_str = self.lng_entry.get().strip()

        if not lat_str or not lng_str:

            raise ValueError("緯度と経度を入力してください。")

        return float(lat_str), float(lng_str)



    def _on_parse_url(self) -> None:

        try:

            lat, lng = parse_google_maps_url(self.url_entry.get())

            self._write_coordinate_fields(lat, lng)

            self._sync_map_from_fields()

            self._set_status(f"座標を取得しました: {lat:.8f}, {lng:.8f}")

        except (GoogleMapsUrlError, ValueError) as exc:

            messagebox.showerror("解析エラー", str(exc))



    def _on_open_zenrin(self) -> None:

        if self.zenrin_paused:

            self._set_status("ゼンリン機能は一時停止中です。Google Mapsの座標取得を確認してください。")

            return

        try:

            lat, lng = self._get_coordinates()
            credentials = self.zenrin.get_sales_support_credentials()
            if credentials:
                user_id, password = credentials
                self.clipboard_clear()
                self.clipboard_append(f"ID: {user_id}\nPASSWORD: {password}")
                self.update()

            self.zenrin.open_bluemap_in_browser(lat, lng)

            if credentials:
                self._set_status(
                    "ゼンリンセールスサポートを開き、ログイン情報をクリップボードへコピーしました。"
                )
            else:
                self._set_status("ゼンリンブルーマップをブラウザで開きました。")

        except ValueError as exc:

            messagebox.showerror("入力エラー", str(exc))



    def _on_search_chiban(self) -> None:

        if self.zenrin_paused:

            self._set_status("地番検索は一時停止中です。Google Mapsの座標取得を確認してください。")

            return

        try:

            lat, lng = self._get_coordinates()

            self.candidates = self.zenrin.search_by_coordinates(lat, lng)

            labels = [self._format_candidate_label(c) for c in self.candidates]

            self.candidate_menu.configure(values=labels)

            self.candidate_var.set(labels[0])

            self._apply_candidate(self.candidates[0])

            mode = "デモ" if self.zenrin.is_mock_mode else "API"

            self._set_status(f"地番候補 {len(self.candidates)} 件を取得しました（{mode}）")

        except (ZenrinApiError, ValueError) as exc:

            messagebox.showerror("検索エラー", str(exc))



    def _format_candidate_label(self, candidate: ChibanCandidate) -> str:

        dist = f" ({candidate.distance_m:.1f}m)" if candidate.distance_m is not None else ""

        return f"{candidate.chiban} - {candidate.address}{dist}"



    def _on_candidate_selected(self, _value: str) -> None:

        index = self._get_selected_candidate_index()

        if index is not None:

            self._apply_candidate(self.candidates[index])



    def _get_selected_candidate_index(self) -> Optional[int]:

        selected = self.candidate_var.get()

        for i, candidate in enumerate(self.candidates):

            if self._format_candidate_label(candidate) == selected:

                return i

        return None



    def _apply_candidate(self, candidate: ChibanCandidate) -> None:

        self.chiban_entry.delete(0, tk.END)

        self.chiban_entry.insert(0, candidate.chiban)

        self.address_entry.delete(0, tk.END)

        self.address_entry.insert(0, candidate.address)



    def _on_generate_word(self) -> None:

        try:

            lat, lng = self._get_coordinates()

            chiban = self.chiban_entry.get().strip()

            address = self.address_entry.get().strip()

            if not chiban:

                raise ValueError("地番を入力してください。")

            if not address:

                raise ValueError("住所を入力してください。")



            google_url = self.url_entry.get().strip() or build_google_maps_url(lat, lng)

            word_path = generate_word_document(address, chiban, lat, lng, google_url)



            record = PropertyRecord.new(

                google_url=google_url,

                latitude=lat,

                longitude=lng,

                chiban=chiban,

                address=address,

                word_path=str(word_path),

            )

            self.history_repo.save(record)

            self._refresh_history()

            self._set_status(f"Wordを生成しました: {word_path.name}")

            messagebox.showinfo("完了", f"Wordファイルを保存しました。\n{word_path}")

        except (WordGeneratorError, ValueError) as exc:

            messagebox.showerror("生成エラー", str(exc))



    def _on_batch_csv(self) -> None:

        csv_path = filedialog.askopenfilename(

            title="CSVファイルを選択",

            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],

        )

        if not csv_path:

            return



        success = 0

        errors: list[str] = []

        try:

            with open(csv_path, encoding="utf-8-sig", newline="") as f:

                reader = csv.DictReader(f)

                for i, row in enumerate(reader, start=1):

                    try:

                        self._process_batch_row(row)

                        success += 1

                    except Exception as exc:

                        errors.append(f"行{i}: {exc}")

        except OSError as exc:

            messagebox.showerror("ファイルエラー", str(exc))

            return



        self._refresh_history()

        summary = f"一括処理完了: 成功 {success} 件"

        if errors:

            summary += f", 失敗 {len(errors)} 件"

            messagebox.showwarning("一括処理結果", summary + "\n\n" + "\n".join(errors[:10]))

        else:

            messagebox.showinfo("一括処理結果", summary)

        self._set_status(summary)



    def _process_batch_row(self, row: dict) -> None:

        google_url = (row.get("google_url") or row.get("url") or "").strip()

        lat_str = (row.get("latitude") or row.get("lat") or "").strip()

        lng_str = (row.get("longitude") or row.get("lng") or "").strip()



        if google_url:

            lat, lng = parse_google_maps_url(google_url)

        elif lat_str and lng_str:

            lat, lng = float(lat_str), float(lng_str)

            google_url = build_google_maps_url(lat, lng)

        else:

            raise ValueError("google_url または latitude,longitude が必要です")



        candidates = self.zenrin.search_by_coordinates(lat, lng)

        candidate = candidates[0]

        chiban = (row.get("chiban") or candidate.chiban).strip()

        address = (row.get("address") or candidate.address).strip()



        word_path = generate_word_document(address, chiban, lat, lng, google_url)

        record = PropertyRecord.new(

            google_url=google_url,

            latitude=lat,

            longitude=lng,

            chiban=chiban,

            address=address,

            word_path=str(word_path),

        )

        self.history_repo.save(record)



    def _on_clear(self) -> None:

        self.url_entry.delete(0, tk.END)

        self.lat_entry.delete(0, tk.END)

        self.lng_entry.delete(0, tk.END)

        self.address_entry.delete(0, tk.END)

        self.chiban_entry.delete(0, tk.END)

        self.candidates = []

        self.candidate_menu.configure(values=["（検索してください）"])

        self.candidate_var.set("（検索してください）")

        self._set_status("入力をクリアしました")



    def _refresh_history(self) -> None:

        records = self.history_repo.list_all()

        self.history_list.delete(0, tk.END)

        self._history_records = records

        for record in records:

            label = f"[{record.created_at}] {record.chiban} - {record.address}"

            self.history_list.insert(tk.END, label)



    def _on_history_select(self, _event: tk.Event) -> None:

        selection = self.history_list.curselection()

        if selection:

            self.selected_history_id = self._history_records[selection[0]].id



    def _on_open_word(self) -> None:

        if self.selected_history_id is None:

            messagebox.showinfo("履歴", "履歴から項目を選択してください。")

            return

        record = self.history_repo.get_by_id(self.selected_history_id)

        if not record or not os.path.exists(record.word_path):

            messagebox.showerror("エラー", "ファイルが見つかりません。")

            return

        os.startfile(record.word_path)



    def _on_reload_history(self) -> None:

        if self.selected_history_id is None:

            messagebox.showinfo("履歴", "履歴から項目を選択してください。")

            return

        record = self.history_repo.get_by_id(self.selected_history_id)

        if not record:

            return

        self.url_entry.delete(0, tk.END)

        self.url_entry.insert(0, record.google_url)

        self.lat_entry.delete(0, tk.END)

        self.lat_entry.insert(0, str(record.latitude))

        self.lng_entry.delete(0, tk.END)

        self.lng_entry.insert(0, str(record.longitude))

        self.chiban_entry.delete(0, tk.END)

        self.chiban_entry.insert(0, record.chiban)

        self.address_entry.delete(0, tk.END)

        self.address_entry.insert(0, record.address)

        self._sync_map_from_fields()

        self._set_status(f"履歴 #{record.id} を読み込みました")





def run_app() -> None:

    app = ChibanSurveyApp()

    app.mainloop()


