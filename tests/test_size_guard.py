import subprocess

from bridget.size_guard import (
    SizeStatus,
    check_file_size,
    check_folder,
    check_git_staged,
)


def _sparse_file(path, size_bytes: int) -> None:
    """Creates a file that reports as `size_bytes` via stat() without
    actually writing that much data to disk -- lets a test simulate a
    150MB file without using 150MB of real disk space.
    """
    with open(path, "wb") as f:
        if size_bytes > 0:
            f.seek(size_bytes - 1)
            f.write(b"\0")


def test_small_file_is_ok(tmp_path):
    p = tmp_path / "small.txt"
    p.write_text("hello")

    result = check_file_size(p)

    assert result.status == SizeStatus.OK


def test_file_over_soft_limit_under_hard_limit_is_warn(tmp_path):
    p = tmp_path / "medium.bin"
    _sparse_file(p, 60 * 1024 * 1024)  # 60MB: over the 50MB soft limit, under the 100MB hard limit

    result = check_file_size(p)

    assert result.status == SizeStatus.WARN


def test_file_over_hard_limit_is_blocked(tmp_path):
    p = tmp_path / "huge.bin"
    _sparse_file(p, 150 * 1024 * 1024)  # 150MB: over GitHub's 100MB hard limit

    result = check_file_size(p)

    assert result.status == SizeStatus.BLOCKED
    assert "hard limit" in result.reason


def test_missing_file_is_blocked_with_clear_reason(tmp_path):
    result = check_file_size(tmp_path / "does_not_exist.pdf")

    assert result.status == SizeStatus.BLOCKED
    assert "not found" in result.reason


def test_custom_limits_are_respected(tmp_path):
    p = tmp_path / "small.bin"
    _sparse_file(p, 2 * 1024 * 1024)  # 2MB

    result = check_file_size(p, hard_limit=1024 * 1024, soft_limit=512 * 1024)  # 1MB hard, 512KB soft

    assert result.status == SizeStatus.BLOCKED


def test_check_folder_finds_and_sorts_by_size_descending(tmp_path):
    _sparse_file(tmp_path / "big.bin", 150 * 1024 * 1024)
    (tmp_path / "small.txt").write_text("tiny")
    _sparse_file(tmp_path / "medium.bin", 60 * 1024 * 1024)

    results = check_folder(tmp_path)

    assert len(results) == 3
    assert results[0].status == SizeStatus.BLOCKED  # big.bin, largest first
    assert results[1].status == SizeStatus.WARN  # medium.bin
    assert results[2].status == SizeStatus.OK  # small.txt


def _git(args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def test_check_git_staged_only_checks_staged_files(tmp_path):
    _git(["init"], cwd=tmp_path)
    _git(["config", "user.email", "test@example.com"], cwd=tmp_path)
    _git(["config", "user.name", "Test"], cwd=tmp_path)

    _sparse_file(tmp_path / "staged_huge.bin", 150 * 1024 * 1024)
    (tmp_path / "unstaged_huge.bin").write_bytes(b"x" * 10)  # not staged -- should be ignored
    _git(["add", "staged_huge.bin"], cwd=tmp_path)

    results = check_git_staged(cwd=tmp_path)

    assert len(results) == 1
    assert results[0].path.endswith("staged_huge.bin")
    assert results[0].status == SizeStatus.BLOCKED


def test_check_git_staged_empty_when_nothing_staged(tmp_path):
    _git(["init"], cwd=tmp_path)
    _git(["config", "user.email", "test@example.com"], cwd=tmp_path)
    _git(["config", "user.name", "Test"], cwd=tmp_path)

    results = check_git_staged(cwd=tmp_path)

    assert results == []
