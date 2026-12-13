import os
import time
import requests
import shutil
import pytest
from subprocess import Popen, PIPE, STDOUT, TimeoutExpired
from pathlib import Path
from uuid import uuid4

from ru.hse.client.Client import Client


def _wait_server(process, timeout_s: float = 12.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("Java server exited before becoming ready")
        try:
            # This route is installed last; opening the TCP port alone is too early.
            response = requests.post(
                "http://127.0.0.1:7000/account/balance",
                json={"login": "readiness-probe", "session": 0},
                timeout=0.5,
            )
            if response.status_code == 200:
                return
        except requests.RequestException:
            time.sleep(0.1)
    raise RuntimeError("Server routes did not become ready")


def _stop_server(process) -> None:
    try:
        process.communicate("stop\n", timeout=5)
    except TimeoutExpired:
        process.terminate()
        try:
            process.wait(timeout=3)
        except TimeoutExpired:
            process.kill()
            process.wait(timeout=3)


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self, tmp_path_factory):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield "external-server"
            return

        java = shutil.which("java")
        if java is None:
            raise RuntimeError("Java 17 or newer is required")
        project_root = Path(__file__).resolve().parents[4]
        # Isolate the server database from the source tree and previous runs.
        server_dir = tmp_path_factory.mktemp("java-server")
        shutil.copytree(project_root / "server", server_dir, dirs_exist_ok=True)
        with (server_dir / "server.log").open("w") as log:
            process = Popen(
                [java, "-jar", "HomeTask04Java.jar"],
                cwd=server_dir,
                stdin=PIPE,
                stdout=log,
                stderr=STDOUT,
                text=True,
            )
            try:
                _wait_server(process)
                yield "local-server"
            finally:
                _stop_server(process)

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"), None)

    def test_client_register_success(self):
        # arrange
        rand_value = uuid4().hex[:20]
        login = f"loginRegisterCorrect_{rand_value}"

        # act
        account = self.client.register(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)

    def test_client_login_success(self):
        # arrange
        rand_value = uuid4().hex[:20]
        login = f"loginCorrectForRelogin_{rand_value}"
        account = self.client.register(login, "somePassword")
        self.client.logout(account)

        # act
        account = self.client.login(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)

    def test_account_operations_against_java(self):
        login = "money_" + uuid4().hex[:20]
        account = self.client.register(login, "somePassword")
        try:
            assert account is not None
            assert self.client.deposit(account, 100.0) == 100.0
            assert self.client.withdraw(account, 40.0) == 60.0
            assert self.client.get_balance(account) == 60.0
        finally:
            self.client.logout(account)
