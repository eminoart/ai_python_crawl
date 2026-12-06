"""테스트 공용: 독자 프로젝트를 임시 폴더에 복사하고 모의 서버를 띄운다.

- 프로젝트(.claude/ 통째)를 tmp_path에 복사해 그 안에서 실행한다.
  저장소의 scripts/selectors.json은 테스트가 건드리지 않는다.
- 모의 서버 /news/(v1·v2)를 빈 포트에 띄우고, 예제의 time.sleep
  (요청 간격 1초)은 기다리지 않게 바꿔 횟수만 센다.
"""
import importlib.util
import shutil
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import pytest

from mock_server.app import MockApp, create_server
from mock_server.news import NewsSite

CH11 = Path(__file__).parent.parent
SKILL_REL = ".claude/skills/news-collector"
SKILL = CH11 / SKILL_REL
DATA = Path(__file__).parent / "data"


@contextmanager
def running(layout):
    sites = [NewsSite(layout=layout)] if layout else []
    app = MockApp(sites)
    server = create_server(app, 0, quiet=True)  # 0: 빈 포트 아무거나
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/news/"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def v1():
    with running("v1") as url:
        yield url


@pytest.fixture
def v2():
    with running("v2") as url:
        yield url


@pytest.fixture
def sleeps(monkeypatch):
    """time.sleep을 기다리지 않는 기록으로 바꾼다."""
    record = []
    monkeypatch.setattr(time, "sleep", record.append)
    return record


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def project(tmp_path, monkeypatch):
    """독자 프로젝트 사본(.claude/만). 지금 폴더를 그 안으로 옮긴다."""
    shutil.copytree(CH11 / ".claude", tmp_path / ".claude",
                    ignore=shutil.ignore_patterns("__pycache__"))
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def scripts(project):
    return project / SKILL_REL / "scripts"


@pytest.fixture
def collect(scripts, sleeps):
    return load(scripts / "collect.py", "collect")


@pytest.fixture
def check(scripts):
    return load(scripts / "check.py", "check")


@pytest.fixture
def set_baseline(scripts, check, monkeypatch):
    """사람용 set_baseline.py. 'from check import'는 위 check를 쓴다."""
    monkeypatch.setitem(sys.modules, "check", check)
    return load(scripts / "set_baseline.py", "set_baseline")


def call(module, args, monkeypatch, base=None):
    """명령행처럼 main()을 부른다. 종료 코드를 돌려준다."""
    with monkeypatch.context() as patch:
        if base:
            patch.setattr(module, "BASE_URL", base)
        patch.setattr(sys, "argv", [module.__name__ + ".py", *args])
        try:
            module.main()
        except SystemExit as stop:
            if isinstance(stop.code, str):
                print(stop.code, file=sys.stderr)
                return 1
            return stop.code or 0
    return 0


@pytest.fixture
def run(collect, check, set_baseline, monkeypatch):
    """run('collect', base, *인자) / run('check', None, *인자)."""
    modules = {"collect": collect, "check": check,
               "set_baseline": set_baseline}

    def go(name, base=None, *args):
        return call(modules[name], list(args), monkeypatch, base)
    return go
