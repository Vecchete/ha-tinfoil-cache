"""What Home Assistant reads of the app: settings, texts and the version. Needs no Docker."""
import pathlib
import re
import subprocess

import pytest
import yaml

APP = pathlib.Path(__file__).resolve().parent.parent / "tinfoil_cache"
CONFIG = yaml.safe_load((APP / "config.yaml").read_text())
GOOD = ["1.1.1.1", "192.0.2.53:5353", "[2606:4700:4700::1111]", "[::1]:53"]
BAD = ["", "dns.google", "1.1.1", "2606:4700:4700::1111", "1.1.1.1; }", "1.1.1.1 9.9.9.9", "$(id)", "1.1.1.1\n9.9.9.9"]


def test_the_version_is_on_top_of_the_changelog():
    assert re.search(r"^## (.+)$", (APP / "CHANGELOG.md").read_text(), re.M)[1] == CONFIG["version"]


def test_no_backup_holds_the_pictures():
    left_out = lambda p: any(pathlib.PurePath(p).match(x) for x in CONFIG["backup_exclude"])
    assert left_out("/data/apps/data/0a1b2c3d_tinfoil_cache/pictures")
    assert left_out("/data/apps/data/0a1b2c3d_tinfoil_cache/incoming")
    assert not left_out("/data/apps/data/0a1b2c3d_tinfoil_cache/options.json")


def test_the_image_is_pulled_and_never_built_at_home():
    # Home Assistant puts an image it built itself into every backup
    assert CONFIG["image"] == "ghcr.io/vecchete/tinfoil-cache"


@pytest.mark.parametrize("language", ["en", "pt-BR"])
def test_every_option_and_port_has_its_words(language):
    words = yaml.safe_load((APP / "translations" / f"{language}.yaml").read_text())
    assert set(words["configuration"]) == set(CONFIG["options"]) == set(CONFIG["schema"])
    assert all(w["name"] and w["description"] for w in words["configuration"].values())
    assert set(words["network"]) == set(CONFIG["ports"])


def test_the_dns_servers_of_the_options():
    rule = re.fullmatch(r"match\((.*)\)", CONFIG["schema"]["dns_servers"][0])[1]
    fits = lambda v: bool(re.compile(rule).fullmatch(v))
    assert all(map(fits, GOOD + CONFIG["options"]["dns_servers"]))
    assert not any(map(fits, BAD))


@pytest.mark.parametrize("value, taken", [(v, True) for v in GOOD] + [(v, False) for v in ("dns.google", "1.1.1.1; }", "$(id)", "a\nb")])
def test_run_sh_only_takes_addresses(value, taken):
    script = (APP / "rootfs" / "run.sh").read_text()
    rule = re.search(r'if \[\[ ! "\$servers" =~ (\S+(?:\\ \S*)*) \]\]', script)[1]
    r = subprocess.run(["bash", "-c", f'servers="$1"; [[ "$servers" =~ {rule} ]]', "bash", value], check=False)
    assert (r.returncode == 0) is taken


def test_no_picture_or_program_got_lost():
    for name in ("icon.png", "logo.png", "README.md", "DOCS.md", "Dockerfile", "rootfs/run.sh", "rootfs/etc/nginx/nginx.conf.in"):
        assert (APP / name).stat().st_size > 100
    assert (APP / "rootfs" / "run.sh").stat().st_mode & 0o111
