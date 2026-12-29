"""Tests for hecat.processors.download_media."""

import http.server
import os
import shutil
import subprocess
import threading
from unittest.mock import MagicMock, patch

import pytest

from hecat.processors.download_media import (
    AUDIO_ERROR_KEY,
    AUDIO_FILENAME_KEY,
    build_ydl_options,
    download_single_item,
)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_download_audio_records_postprocessed_filename(tmp_path):
    """Audio extraction records the post-processed filename that exists on disk."""
    src_webm = tmp_path / "sample.webm"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=0.2",
            "-c:a",
            "libopus",
            str(src_webm),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    out_dir = tmp_path / "audio"
    out_dir.mkdir()
    data_file = tmp_path / "data.yml"

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(tmp_path), **kwargs)

        def log_message(self, format, *args):  # pylint: disable=redefined-builtin
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        step = {
            "module_options": {
                "data_file": str(data_file),
                "output_directory": str(out_dir),
                "only_audio": True,
            }
        }
        ydl_opts = build_ydl_options(step["module_options"], is_audio=True)
        # Direct HTTP files have a single generic format without vcodec metadata
        ydl_opts["format"] = "best"
        item = {
            "id": 1,
            "url": f"http://127.0.0.1:{port}/sample.webm",
            "tags": ["music"],
        }
        items = [item]
        ok, err = download_single_item(
            item, items, ydl_opts, AUDIO_FILENAME_KEY, AUDIO_ERROR_KEY, step
        )
        assert ok is True
        assert err is None
        recorded = item[AUDIO_FILENAME_KEY]
        assert not recorded.endswith(".webm")
        assert os.path.isfile(recorded)
    finally:
        server.shutdown()


def test_download_single_item_prefers_requested_downloads_filepath(tmp_path):
    """Uses post-processed filepath from requested_downloads when present."""
    data_file = tmp_path / "data.yml"
    step = {
        "module_options": {
            "data_file": str(data_file),
            "output_directory": str(tmp_path),
            "only_audio": True,
        }
    }
    item = {"id": 1, "url": "https://example.invalid/video", "tags": ["music"]}
    items = [item]

    fake_ydl = MagicMock()
    fake_ydl.__enter__.return_value = fake_ydl
    fake_ydl.extract_info.return_value = {
        "id": "abc",
        "ext": "webm",
        "requested_downloads": [{"filepath": str(tmp_path / "abc.mp3")}],
    }
    fake_ydl.prepare_filename.return_value = str(tmp_path / "abc.webm")

    with patch("hecat.processors.download_media.yt_dlp.YoutubeDL", return_value=fake_ydl):
        ok, err = download_single_item(
            item, items, {}, AUDIO_FILENAME_KEY, AUDIO_ERROR_KEY, step
        )

    assert ok is True
    assert err is None
    assert item[AUDIO_FILENAME_KEY] == str(tmp_path / "abc.mp3")


def test_download_single_item_falls_back_to_prepare_filename(tmp_path):
    """Falls back to prepare_filename when requested_downloads is absent."""
    data_file = tmp_path / "data.yml"
    step = {
        "module_options": {
            "data_file": str(data_file),
            "output_directory": str(tmp_path),
            "only_audio": False,
        }
    }
    item = {"id": 2, "url": "https://example.invalid/video", "tags": ["video"]}
    items = [item]

    fake_ydl = MagicMock()
    fake_ydl.__enter__.return_value = fake_ydl
    fake_ydl.extract_info.return_value = {"id": "abc", "ext": "mp4"}
    fake_ydl.prepare_filename.return_value = str(tmp_path / "abc.mp4")

    with patch("hecat.processors.download_media.yt_dlp.YoutubeDL", return_value=fake_ydl):
        ok, err = download_single_item(
            item, items, {}, "video_filename", "video_download_error", step
        )

    assert ok is True
    assert err is None
    assert item["video_filename"] == str(tmp_path / "abc.mp4")
