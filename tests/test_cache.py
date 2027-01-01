"""The app's image against a pretend Tinfoil server. Needs Docker. IMAGE names a built image, else it's built here."""
import http.client
import json
import os
import pathlib
import subprocess
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

HERE = pathlib.Path(__file__).resolve().parent
PICTURE = b"\xff\xd8\xff\xe0" + bytes(range(256)) * 40 + b"\xff\xd9"
ICON = "/{}/128/128/icon.jpg"


def docker(*args, check=True, **more):
    r = subprocess.run(["docker", *args], capture_output=True, text=True, check=False, **more)
    if check and r.returncode:
        raise AssertionError(f"docker {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout.strip()


@pytest.fixture(scope="session")
def image():
    name = os.environ.get("IMAGE")
    if not name:
        name = "tinfoil-cache:test"
        docker("build", "-q", "-t", name, str(HERE.parent / "tinfoil_cache"))
    return name


@pytest.fixture
def network():
    name = f"tinfoil-{uuid.uuid4().hex[:8]}"
    docker("network", "create", name)
    yield name
    docker("network", "rm", name, check=False)


class Box:
    """A container with its port on this computer."""

    def __init__(self, name, port):
        self.name = name
        host = docker("port", name, str(port)).splitlines()[0]
        self.port = int(host.rsplit(":", 1)[1])

    def ask(self, path, method="GET", headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=40)
        try:
            c.request(method, path, headers=headers or {})
            r = c.getresponse()
            try:
                body = r.read()
            except http.client.IncompleteRead as e:
                body = e.partial
            return r.status, body
        finally:
            c.close()

    def wait(self, path):
        for _ in range(100):
            try:
                if self.ask(path)[0] == 200:
                    return self
            except OSError:
                pass
            time.sleep(0.2)
        raise AssertionError(f"{self.name} does not answer: {docker('logs', self.name, check=False)}")

    def run(self, *command):
        return docker("exec", self.name, *command)

    def files(self):
        return sorted(self.run("find", "/data/pictures", "/data/incoming", "-type", "f").split())


@pytest.fixture
def tinfoil(network):
    name = f"{network}-server"
    docker("run", "-d", "--name", name, "--network", network, "--network-alias", "img.tinfoil.io", "-p", "127.0.0.1::80",
           "-v", f"{HERE}/pretend_tinfoil.py:/server.py:ro", "python:3.14-alpine", "python", "/server.py")
    box = Box(name, 80).wait("/questions")
    box.questions = lambda: json.loads(box.ask("/questions")[1])
    yield box
    docker("rm", "-f", name, check=False)


@pytest.fixture
def start(image, network):
    """Starts the app. The DNS server of a Docker network knows the pretend server by its real name."""
    made = []

    def make(dns=("127.0.0.11",), volume=None, options=None, more=()):
        volume = volume or f"{network}-data-{len(made)}"
        name = f"{network}-app-{len(made)}"
        made.append((name, volume))
        docker("volume", "create", volume)
        text = json.dumps({"dns_servers": list(dns)} if options is None else options)
        docker("run", "--rm", "-i", "-v", f"{volume}:/data", "--entrypoint", "sh", image, "-c", "cat > /data/options.json", input=text)
        docker("run", "-d", "--name", name, "--network", network, "-p", "127.0.0.1::8080", "-v", f"{volume}:/data", *more, image)
        box = Box(name, 8080).wait("/health")
        box.volume = volume
        return box

    yield make
    for name, _ in made:
        docker("rm", "-f", name, check=False)
    for volume in {v for _, v in made}:
        docker("volume", "rm", volume, check=False)


def test_a_picture_is_fetched_once_and_kept(start, tinfoil):
    app, path = start(), ICON.format("0100000000001000")
    assert app.ask(path) == (200, PICTURE)
    assert app.ask(path) == (200, PICTURE)
    assert [q["path"] for q in tinfoil.questions()] == [path]
    assert app.files() == [f"/data/pictures{path}"]


def test_banners_and_screenshots_too(start, tinfoil):
    app = start()
    for name in ("hero.jpg", "ss-0.jpg", "ss-12.jpg"):
        path = f"/0100000000001000/1280/720/{name}"
        assert app.ask(path) == app.ask(path) == (200, PICTURE)
    assert len(tinfoil.questions()) == len(app.files()) == 3


def test_kept_pictures_come_while_tinfoil_is_down(start, tinfoil):
    app, path = start(), ICON.format("0100000000001000")
    app.ask(path)
    docker("stop", "-t", "0", tinfoil.name)
    assert app.ask(path) == (200, PICTURE)
    assert app.ask(ICON.format("0100000000009000"))[0] in (502, 504)


def test_kept_pictures_come_without_any_dns(start, tinfoil):
    app, path = start(), ICON.format("0100000000001000")
    app.ask(path)
    again = start(dns=("192.0.2.1",), volume=app.volume)
    assert again.ask(path) == (200, PICTURE)
    before = time.monotonic()
    assert again.ask(ICON.format("0100000000009000"))[0] in (502, 504)
    assert time.monotonic() - before < 15


def test_what_tinfoil_does_not_have_is_asked_again(start, tinfoil):
    app, path = start(), ICON.format("0100000000002000")
    assert app.ask(path)[0] == 404
    assert app.files() == []
    assert app.ask(path) == (200, PICTURE)


def test_a_page_is_not_kept_as_a_picture(start, tinfoil):
    app = start()
    assert app.ask(ICON.format("0100000000003000")) == (200, b"<html>Please sign in</html>")
    assert app.files() == []


def test_half_a_picture_is_not_kept(start, tinfoil):
    app = start()
    app.ask(ICON.format("0100000000004000"))
    time.sleep(0.5)
    assert app.files() == []


def test_a_picture_without_a_size_is_kept(start, tinfoil):
    app, path = start(), ICON.format("0100000000005000")
    assert app.ask(path) == app.ask(path) == (200, PICTURE)
    assert len(tinfoil.questions()) == 1


@pytest.mark.parametrize("title", ["0100000000001000", "0100000000007000"])
def test_a_question_without_a_body_keeps_nothing(start, tinfoil, title):
    app, path = start(), ICON.format(title)
    assert app.ask(path, "HEAD")[0] == 200
    time.sleep(0.5)
    assert app.files() == []
    assert app.ask(path) == (200, PICTURE)


def test_many_ask_for_the_same_picture(start, tinfoil):
    app, path = start(), ICON.format("0100000000006000")
    with ThreadPoolExecutor(8) as pool:
        assert set(pool.map(app.ask, [path] * 8)) == {(200, PICTURE)}
    assert app.files() == [f"/data/pictures{path}"]


def test_other_addresses_are_passed_on_and_not_kept(start, tinfoil):
    app = start()
    for path in ("/", "/robots.txt", "/0100000000001000/128/128/", "/0100000000001000/icon.jpg", "/0100000000001000/128/128/icon.txt"):
        assert app.ask(path)[0] == 200
    assert app.files() == []


@pytest.mark.parametrize("path", ["/../options.json", "/%2e%2e/options.json", "/..%2foptions.json", "/0100000000001000/../../options.json"])
def test_the_options_cannot_be_read(start, tinfoil, path):
    assert b"dns_servers" not in start().ask(path)[1]


def test_it_never_asks_itself(start, network):
    app = start()
    docker("network", "disconnect", network, app.name)
    docker("network", "connect", "--alias", "img.tinfoil.io", network, app.name)
    app = Box(app.name, 8080).wait("/health")
    # the app listens on 8080, so its own port 80 leads there only with a helper
    docker("run", "-d", "--rm", "--name", f"{network}-loop", "--network", f"container:{app.name}", "python:3.14-alpine", "python", "-c",
           "import socket,threading\n"
           "def go(a):\n"
           "    b=socket.create_connection(('127.0.0.1',8080))\n"
           "    def copy(x,y):\n"
           "        while (d:=x.recv(65536)): y.sendall(d)\n"
           "        y.shutdown(1)\n"
           "    threading.Thread(target=copy,args=(a,b),daemon=True).start(); copy(b,a)\n"
           "s=socket.create_server(('',80))\n"
           "while True: threading.Thread(target=go,args=(s.accept()[0],),daemon=True).start()\n")
    try:
        time.sleep(1)
        status, text = app.ask(ICON.format("0100000000001000"))
        assert status == 508 and b"dns_servers" in text
        assert app.files() == []
    finally:
        docker("rm", "-f", f"{network}-loop", check=False)


def test_nothing_about_the_home_goes_to_tinfoil(start, tinfoil):
    home = {"X-Forwarded-For": "192.0.2.20", "X-Forwarded-Host": "img.tinfoil.io", "X-Forwarded-Proto": "http", "X-Real-IP": "192.0.2.20",
            "Via": "1.1 home"}
    start().ask(ICON.format("0100000000001000"), headers=home)
    sent = tinfoil.questions()[0]["headers"]
    assert sent["host"] == "img.tinfoil.io"
    assert not {k.lower() for k in home} & set(sent)
    assert "192.0.2.20" not in json.dumps(sent)


def test_pictures_copied_in_by_hand(start, tinfoil):
    app = start()
    app.run("sh", "-c", "mkdir -p /data/pictures/0100000000001000/128/128 && printf mine > /data/pictures/0100000000001000/128/128/icon.jpg"
                        " && chown -R root:root /data/pictures/0100000000001000 && chmod 755 /data/pictures/0100000000001000")
    assert app.ask(ICON.format("0100000000001000")) == (200, b"mine")
    assert tinfoil.questions() == []
    docker("restart", "-t", "2", app.name)
    app = Box(app.name, 8080).wait("/health")
    for _ in range(50):  # nginx gets the folders in the background
        if not app.run("find", "/data/pictures", "!", "-user", "nginx"):
            break
        time.sleep(0.2)
    banner = "/0100000000001000/1280/720/hero.jpg"
    assert app.ask(banner) == app.ask(banner) == (200, PICTURE)
    assert len(tinfoil.questions()) == 1


def test_the_log_says_where_a_picture_came_from(start, tinfoil):
    app, path = start(), ICON.format("0100000000001000")
    app.ask(path)
    app.ask(path)
    app.ask("/health")
    lines = [x for x in docker("logs", app.name).splitlines() if path in x]
    assert len(lines) == 2
    assert lines[0].endswith(f"{path} 200 from Tinfoil")
    assert lines[1].endswith(f"{path} 200 from the cache")
    assert "/health" not in docker("logs", app.name)


def test_the_log_has_the_time_of_the_home(start, tinfoil):
    app, path = start(more=("-e", "TZ=Asia/Kolkata")), ICON.format("0100000000001000")
    app.ask(path)
    assert [x for x in docker("logs", app.name).splitlines() if path in x][0].split()[0].endswith("+05:30")


def test_leftovers_of_a_stop_are_gone(start, tinfoil):
    app = start()
    app.run("sh", "-c", "echo half > /data/incoming/0000000001")
    docker("restart", "-t", "2", app.name)
    assert Box(app.name, 8080).wait("/health").files() == []


@pytest.mark.parametrize("options", [{}, {"dns_servers": []}])
def test_it_starts_without_dns_servers_in_the_options(start, options):
    assert "resolver 1.1.1.1 9.9.9.9 " in start(options=options).run("cat", "/etc/nginx/nginx.conf")


def test_it_stops_quickly(start, tinfoil):
    app = start()
    before = time.monotonic()
    docker("stop", "-t", "10", app.name)
    assert time.monotonic() - before < 8
