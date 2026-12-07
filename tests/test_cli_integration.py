from click.testing import CliRunner
from git import Repo

from auto_commit.cli import main


def init_repo(path, initial_files=None):
    repo = Repo.init(path)
    with repo.config_writer() as config:
        config.set_value("user", "name", "Integration Test")
        config.set_value("user", "email", "integration@example.com")

    for name, content in (initial_files or {}).items():
        file_path = path / name
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content)

    if initial_files:
        repo.index.add(list(initial_files))
        repo.index.commit("initial commit")
    return repo


def committed_paths(repo):
    output = repo.git.diff_tree("--no-commit-id", "--name-only", "-r", "HEAD")
    return output.splitlines()


def run_cli(repo, monkeypatch, *args, input=None):
    monkeypatch.chdir(repo.working_tree_dir)
    return CliRunner().invoke(main, args=args, input=input)


def test_commits_staged_snapshot_without_unstaged_or_untracked_files(
    tmp_path, monkeypatch
):
    repo = init_repo(
        tmp_path,
        {"staged.txt": "base\n", "unstaged.txt": "base\n"},
    )
    (tmp_path / "staged.txt").write_text("staged version\n")
    repo.index.add(["staged.txt"])
    (tmp_path / "staged.txt").write_text("later unstaged version\n")
    (tmp_path / "unstaged.txt").write_text("unstaged modification\n")
    (tmp_path / "untracked.txt").write_text("untracked content\n")

    result = run_cli(repo, monkeypatch, input="y\n")

    assert result.exit_code == 0, result.output
    assert committed_paths(repo) == ["staged.txt"]
    committed_content = (repo.head.commit.tree / "staged.txt").data_stream.read()
    assert committed_content == b"staged version\n"
    assert (tmp_path / "staged.txt").read_text() == "later unstaged version\n"
    assert (tmp_path / "unstaged.txt").read_text() == "unstaged modification\n"
    assert (tmp_path / "untracked.txt").exists()
    assert "Files to commit:" in result.output
    assert "staged.txt" in result.output
    assert "unstaged.txt" not in result.output
    assert "untracked.txt" not in result.output


def test_preview_lists_all_multiple_files_in_the_commit(tmp_path, monkeypatch):
    repo = init_repo(tmp_path, {"base.txt": "base\n"})
    for name in ("src/first.py", "docs/guide.md"):
        file_path = tmp_path / name
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text("new content\n")
        repo.index.add([name])

    result = run_cli(repo, monkeypatch, input="y\n")

    expected_paths = ["docs/guide.md", "src/first.py"]
    assert result.exit_code == 0, result.output
    assert committed_paths(repo) == expected_paths
    preview = result.output.split("Files to commit:", 1)[1]
    assert all(path in preview for path in expected_paths)


def test_dry_run_preview_matches_later_commit(tmp_path, monkeypatch):
    repo = init_repo(tmp_path, {"base.txt": "base\n"})
    for name in ("one.txt", "two.txt"):
        (tmp_path / name).write_text(f"{name}\n")
        repo.index.add([name])

    dry_run = run_cli(repo, monkeypatch, "--dry-run")
    commit = run_cli(repo, monkeypatch, input="y\n")

    assert dry_run.exit_code == 0, dry_run.output
    assert commit.exit_code == 0, commit.output
    assert "one.txt" in dry_run.output and "two.txt" in dry_run.output
    assert committed_paths(repo) == ["one.txt", "two.txt"]


def test_unstaged_and_untracked_only_do_not_create_a_commit(tmp_path, monkeypatch):
    repo = init_repo(tmp_path, {"tracked.txt": "base\n"})
    (tmp_path / "tracked.txt").write_text("unstaged edit\n")
    (tmp_path / "untracked.txt").write_text("new file\n")

    result = run_cli(repo, monkeypatch, input="y\n")

    assert result.exit_code == 0, result.output
    assert "No staged changes to commit" in result.output
    assert repo.head.commit.message.strip() == "initial commit"


def test_empty_repository_has_no_changes_to_commit(tmp_path, monkeypatch):
    repo = init_repo(tmp_path)

    result = run_cli(repo, monkeypatch, input="y\n")

    assert result.exit_code == 0, result.output
    assert "No staged changes to commit" in result.output
    assert not repo.head.is_valid()
