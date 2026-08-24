import json

from bridget.mover import apply_moves, plan_moves


def _write_report(tmp_path, entries):
    path = tmp_path / "report.json"
    path.write_text(json.dumps(entries))
    return path


def test_dry_run_does_not_move_files(tmp_path):
    src = tmp_path / "classic.pdf"
    src.write_bytes(b"content")
    report = _write_report(tmp_path, [{"file_path": str(src), "verdict": "public_domain"}])

    plan = plan_moves(report, tmp_path / "public_domain", tmp_path / "needs_review")
    results = apply_moves(plan, dry_run=True)

    assert results[0][2] == "planned"
    assert src.exists()  # nothing actually moved


def test_apply_moves_public_domain_and_needs_review(tmp_path):
    pd_src = tmp_path / "classic.pdf"
    pd_src.write_bytes(b"content")
    nr_src = tmp_path / "modern.pdf"
    nr_src.write_bytes(b"content")

    report = _write_report(
        tmp_path,
        [
            {"file_path": str(pd_src), "verdict": "public_domain"},
            {"file_path": str(nr_src), "verdict": "needs_review"},
        ],
    )

    pd_dir = tmp_path / "public_domain"
    nr_dir = tmp_path / "needs_review"
    plan = plan_moves(report, pd_dir, nr_dir)
    results = apply_moves(plan, dry_run=False)

    assert all(status == "moved" for _, _, status in results)
    assert (pd_dir / "classic.pdf").exists()
    assert (nr_dir / "modern.pdf").exists()
    assert not pd_src.exists()
    assert not nr_src.exists()


def test_missing_source_file_is_skipped(tmp_path):
    report = _write_report(tmp_path, [{"file_path": str(tmp_path / "ghost.pdf"), "verdict": "public_domain"}])
    plan = plan_moves(report, tmp_path / "public_domain", tmp_path / "needs_review")
    results = apply_moves(plan, dry_run=False)
    assert results[0][2].startswith("skipped")
