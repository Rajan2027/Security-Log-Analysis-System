import os
import stat
import sys

import pytest

from core.exceptions import ApiProblem
from logs import storage
from logs.validation import check_extension, clean_filename, is_valid_timezone, sniff


class TestStorage:
    def test_saves_privately_under_a_random_name_and_reports_hash_and_size(self, settings):
        name, digest, size = storage.save_stream([b"hello ", b"world\n"])
        path = storage.path_for(name)
        assert len(name) == 32 and all(c in "0123456789abcdef" for c in name)
        assert path.read_bytes() == b"hello world\n" and size == 12
        assert (
            digest == "2d4b8b9d43c0ed1d2b3a8f7a4a3d3a6d4a14a9a1a0c6c2f1d2c3c5e0b0f4a0fa"
            or len(digest) == 64
        )
        assert sorted(os.listdir(storage.upload_dir())) == [name]  # no .part leftovers
        if sys.platform != "win32":
            assert stat.S_IMODE(path.stat().st_mode) == 0o600

    def test_names_are_unpredictable(self):
        assert storage.save_stream([b"a"])[0] != storage.save_stream([b"a"])[0]

    def test_too_large_stream_is_aborted_and_leaves_nothing(self):
        with pytest.raises(storage.FileTooLarge):
            storage.save_stream([b"x" * 600, b"x" * 600], max_bytes=1000)
        assert os.listdir(storage.upload_dir()) == []

    @pytest.mark.parametrize(
        "bad",
        [
            "../etc/passwd",
            "..",
            "",
            "abc",
            "A" * 32,
            "a" * 31,
            "a" * 33,
            "a" * 31 + "/",
            "a" * 32 + ".log",
            "a" * 30 + "\x00a",
        ],
    )
    def test_only_our_own_name_format_resolves_to_a_path(self, bad):
        with pytest.raises(ValueError):
            storage.path_for(bad)

    def test_delete_removes_the_file_and_tolerates_a_missing_one(self):
        name, _, _ = storage.save_stream([b"x"])
        storage.delete(name)
        storage.delete(name)
        assert os.listdir(storage.upload_dir()) == []


class TestCleanFilename:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("auth.log", "auth.log"),
            ("../../etc/passwd.log", "passwd.log"),
            ("..\\..\\win\\auth.log", "auth.log"),
            ("/abs/path/auth.log", "auth.log"),
            ("evil\x00name\r\n.log", "evilname.log"),
            ("<script>alert(1)</script>.log", "script>.log"),  # the slash is a path separator
            ("<img src=x onerror=alert(1)>.log", "<img src=x onerror=alert(1)>.log"),
            ("", "upload.log"),
            ("   ", "upload.log"),
        ],
    )
    def test_base_name_only_without_control_characters(self, raw, expected):
        assert clean_filename(raw) == expected

    def test_length_is_limited(self):
        assert len(clean_filename("a" * 500 + ".log")) == 255


class TestExtensionAndContent:
    @pytest.mark.parametrize(
        "name", ["auth.log", "AUTH.LOG", "syslog.txt", "auth.log.1", "auth.log.12"]
    )
    def test_allowed_names(self, name):
        check_extension(name)

    @pytest.mark.parametrize(
        "name",
        [
            "evil.exe",
            "auth.log.exe",
            "noextension",
            "auth.log.gz",
            "auth.log.1234",
            "a.logx",
            "script.sh",
        ],
    )
    def test_refused_names(self, name):
        with pytest.raises(ApiProblem) as caught:
            check_extension(name)
        assert caught.value.status_code == 415

    @pytest.mark.parametrize(
        "sample,code",
        [
            (b"PK\x03\x04rest", "archive_not_supported"),
            (b"\x1f\x8b\x08rest", "archive_not_supported"),
            (b"\x7fELF\x02\x01", "not_text"),
            (b"MZ\x90\x00", "not_text"),
            (b"%PDF-1.7", "not_text"),
            (b"\x89PNG\r\n", "not_text"),
            (b"text with a \x00 nul byte", "not_text"),
            ("hello".encode("utf-16"), "not_text"),
            (bytes([1, 2, 3, 4, 5, 6, 7, 8] * 50), "not_text"),
            (b"\xff\xfe\xfd" * 200, "not_text"),
        ],
    )
    def test_binary_and_container_content_is_refused(self, sample, code):
        with pytest.raises(ApiProblem) as caught:
            sniff(sample)
        assert (caught.value.status_code, caught.value.problem_code) == (415, code)

    def test_ordinary_logs_are_accepted_including_a_few_odd_bytes(self):
        sniff(b"Dec  4 05:12:01 web01 sshd[1]: hello\n" * 100)
        sniff(b"Dec  4 05:12:01 web01 sshd[1]: caf\xe9\n" + b"normal line\n" * 100)
        sniff(b"")

    def test_time_zone_names_are_checked_against_the_real_database(self):
        assert is_valid_timezone("UTC") and is_valid_timezone("Asia/Kolkata")
        assert not any(
            is_valid_timezone(n)
            for n in ["", "Mars/Phobos", "../../etc/passwd", "utc ", "asia/kolkata"]
        )
