import asyncio
import base64
import re
import secrets
import subprocess
import sys
import tempfile
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog
from urllib.parse import urljoin, urlparse


COMMANDS = frozenset({"next", "previous", "first", "last", "goto"})


def load_supabase_config(path: Path) -> tuple[str, str]:
    source = path.read_text(encoding="utf-8")
    if "window.TIMER_SUPABASE_CONFIG" not in source:
        raise ValueError(f"{path.name} tidak berisi konfigurasi timer.")

    values = {}
    for name in ("url", "publishableKey"):
        match = re.search(rf"\b{re.escape(name)}\s*:\s*(['\"])(.*?)\1", source)
        if not match:
            raise ValueError(f"Konfigurasi {name} tidak ditemukan di {path.name}.")
        values[name] = match.group(2)

    if (not values["url"].startswith("https://")
            or not values["publishableKey"]
            or "YOUR_" in values["url"]
            or "YOUR_" in values["publishableKey"]
            or values["publishableKey"].startswith("sb_secret_")):
        raise ValueError("Isi URL dan publishable key Supabase yang valid di supabase-config.js.")
    return values["url"], values["publishableKey"]


def validate_site_url(value: str) -> str:
    parsed = urlparse(value.strip())
    if (parsed.scheme != "https" or not parsed.netloc
            or parsed.username or parsed.password or parsed.query or parsed.fragment):
        raise ValueError("Masukkan alamat situs publik HTTPS tanpa query atau fragment.")
    return value.strip().rstrip("/") + "/"


def apply_command(view, total: int, command: str, slide: int | None = None) -> int:
    if command not in COMMANDS:
        raise ValueError("Perintah slide tidak dikenal.")

    position = int(view.CurrentShowPosition)
    if total < 1 or position < 1 or position > total:
        raise RuntimeError("Posisi slideshow PowerPoint tidak valid.")

    if command == "next" and position < total:
        view.Next()
    elif command == "previous" and position > 1:
        view.Previous()
    elif command == "first" and position != 1:
        view.GotoSlide(1)
    elif command == "last" and position != total:
        view.GotoSlide(total)
    elif command == "goto":
        if type(slide) is not int or slide < 1 or slide > total:
            raise ValueError("Nomor slide tidak valid.")
        if position != slide:
            view.GotoSlide(slide)

    return int(view.CurrentShowPosition)


def choose_presentation() -> Path:
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        selected = filedialog.askopenfilename(
            title="Pilih presentasi PowerPoint",
            filetypes=[("PowerPoint", "*.ppt *.pptx"), ("Semua file", "*.*")],
        )
    finally:
        root.destroy()
    if not selected:
        raise ValueError("Tidak ada file presentasi yang dipilih.")
    file_path = Path(selected)
    if file_path.suffix.lower() not in {".ppt", ".pptx"}:
        raise ValueError("Pilih file dengan ekstensi .ppt atau .pptx.")
    return file_path


def open_powerpoint(file_path: Path):
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    try:
        app = win32com.client.Dispatch("PowerPoint.Application")
        app.Visible = True
        presentation = app.Presentations.Open(str(file_path), True, False, True)
        slideshow = presentation.SlideShowSettings.Run()
        return pythoncom, presentation, slideshow.View
    except Exception:
        pythoncom.CoUninitialize()
        raise


async def run_remote(url: str, key: str, room: str, view, presentation) -> None:
    from realtime import RealtimeSubscribeStates
    from supabase import create_async_client

    client = await create_async_client(url, key)
    channel = client.channel(f"ppt-{room}")

    preview_cache_page = 0
    preview_cache_data_url = ""

    async def publish_snapshot(status: str = "PowerPoint terhubung.") -> None:
        nonlocal preview_cache_page, preview_cache_data_url
        try:
            page = int(view.CurrentShowPosition)
            if page != preview_cache_page:
                preview_cache_page = 0
                preview_cache_data_url = ""
                with tempfile.TemporaryDirectory() as preview_dir:
                    try:
                        preview_path = Path(preview_dir) / "slide.jpg"
                        presentation.Slides(page).Export(str(preview_path), "JPG", 1280, 720)
                        if preview_path.is_file():
                            preview_cache_data_url = "data:image/jpeg;base64," + base64.b64encode(
                                preview_path.read_bytes()
                            ).decode("ascii")
                    except Exception as preview_error:
                        print(f"Gagal membuat preview slide: {preview_error}", file=sys.stderr)
                preview_cache_page = page

            await channel.send_broadcast("snapshot", {
                "hasSlides": True,
                "page": page,
                "total": int(presentation.Slides.Count),
                "status": status,
                "previewDataUrl": preview_cache_data_url,
            })
        except Exception as error:
            print(f"Gagal mengirim status slideshow: {error}", file=sys.stderr)

    def handle_command(message: dict) -> None:
        payload = message.get("payload")
        command = payload.get("command") if isinstance(payload, dict) else None
        slide = payload.get("slide") if isinstance(payload, dict) else None
        if command not in COMMANDS:
            print("Perintah remote tidak valid; diabaikan.", file=sys.stderr)
            return
        try:
            apply_command(view, int(presentation.Slides.Count), command, slide)
            status = "PowerPoint terhubung."
        except Exception as error:
            print(f"PowerPoint gagal menjalankan perintah {command}: {error}", file=sys.stderr)
            status = "PowerPoint tidak dapat menjalankan perintah. Pastikan slideshow masih terbuka."
        asyncio.get_running_loop().create_task(publish_snapshot(status))

    channel.on_broadcast(event="command", callback=handle_command)
    subscription = {}
    try:
        await channel.subscribe(
            lambda status, error: subscription.update(status=status, error=error)
        )
        if subscription.get("status") != RealtimeSubscribeStates.SUBSCRIBED:
            error = subscription.get("error")
            raise RuntimeError(f"Gagal terhubung ke Supabase Realtime: {error or subscription.get('status')}")

        print("Remote PPT terhubung. Slideshow PowerPoint siap dikendalikan.")
        await publish_snapshot()
        while True:
            await asyncio.sleep(1)
            await publish_snapshot()
    finally:
        await client.remove_channel(channel)
        await client.realtime.close()


def build_remote_url(site_url: str, room: str) -> str:
    return f"{urljoin(site_url, 'RemotePPT.html')}?room={room}"


def main() -> int:
    if sys.platform != "win32":
        print("Program pendamping ini hanya berjalan di Windows dengan PowerPoint desktop.", file=sys.stderr)
        return 1

    try:
        url, key = load_supabase_config(Path(__file__).with_name("supabase-config.js"))
        site_url = validate_site_url(input("Alamat situs yang sudah di-deploy (HTTPS): "))
        file_path = choose_presentation()
        pythoncom, presentation, view = open_powerpoint(file_path)
    except (OSError, ValueError, ImportError) as error:
        print(f"Gagal menyiapkan presentasi: {error}", file=sys.stderr)
        return 1

    room = secrets.token_hex(16)
    remote_url = build_remote_url(site_url, room)
    print(f"\nFile dibuka di PowerPoint: {file_path.name}")
    print(f"Link remote (juga disalin ke clipboard): {remote_url}")
    try:
        subprocess.run(["clip"], input=remote_url, text=True, check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"Link tidak dapat disalin otomatis: {error}", file=sys.stderr)
    if not webbrowser.open(remote_url):
        print("Browser tidak dapat dibuka otomatis; gunakan link yang tercetak di atas.")

    try:
        asyncio.run(run_remote(url, key, room, view, presentation))
    except KeyboardInterrupt:
        print("\nKoneksi remote dihentikan. Slideshow PowerPoint tetap terbuka.")
    except Exception as error:
        print(f"Koneksi remote gagal: {error}", file=sys.stderr)
        return 1
    finally:
        pythoncom.CoUninitialize()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
