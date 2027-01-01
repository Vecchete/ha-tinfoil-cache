# Local Tinfoil Cache

Tinfoil asks `http://img.tinfoil.io` for its icons, banners and screenshots. At home your DNS server sends that name to
Home Assistant, so the question comes to this app. It answers with the picture it has. If it has none, it gets the
picture from Tinfoil's server, passes it on and keeps it.

Outside your home there is another DNS server, and Tinfoil talks to its own server as if the app didn't exist.

The installation and the rule for the DNS server are in the
[README](https://github.com/Vecchete/ha-tinfoil-cache#install).

## After an update emptied the pictures

Just use Tinfoil. It asks again for every picture it has to show. To get the icons of all your games at once, open
**Options > Icons and images** in Tinfoil and press **Preload Icons**. **Preload All Images** gets the banners and
screenshots.

## Options

**DNS servers**: the DNS servers the app asks for the real address of `img.tinfoil.io`. The DNS server of your home does
not work here, because it sends the name back to the app. An IPv6 address goes in square brackets, and a port can follow,
as in `192.0.2.53:5353`.

## Port 80 is taken

Tinfoil always uses port 80. If another web server has it, give the app another port under **Network** in the
**Configuration** tab, for example 8054. Then tell that web server to pass `img.tinfoil.io` on to the app. `192.0.2.10` is
Home Assistant.

Caddy:

```text
http://img.tinfoil.io {
  reverse_proxy 192.0.2.10:8054
}
```

nginx:

```text
server {
  listen 80;
  server_name img.tinfoil.io;
  location / {
    proxy_pass http://192.0.2.10:8054;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $remote_addr;
  }
}
```

## The log

Every picture is one line: when, who asked, what for, the answer, and where it came from.

```text
2027-01-01T20:44:39+01:00 192.0.2.20 /0100000000001000/128/128/icon.jpg 200 from the cache
```

| At the end of the line | What it means |
|---|---|
| `200 from the cache` | The app had the picture |
| `200 from Tinfoil` | The app got it from Tinfoil's server and keeps it now |
| `404 from Tinfoil` | Tinfoil's server has no such picture. The app asks again the next time |
| `502` or `504` | Tinfoil's server or the DNS servers of the options didn't answer |
| `508` | The app asked itself. See below |

## The pictures

- They are in the app's own folder, `/data/pictures`, as `TITLE/128/128/icon.jpg`, `TITLE/1280/720/hero.jpg` and
  `TITLE/1280/720/ss-0.jpg`. `TITLE` is the title ID. Pictures you put there yourself are used too.
- No backup of Home Assistant holds them. After a restore the app starts empty and fills itself again.
- The app never deletes a picture. When you uninstall it, they are gone with it.
- Only whole pictures are kept. A page that a network sends in place of a picture is not.

## Uninstall

First remove the rule in your DNS server, then the app. In the other order Tinfoil gets no new pictures at home.

## Something does not work

| What you see | What to do |
|---|---|
| No line in the log when you open Tinfoil | Every picture may be on the SD card already. Open a game you haven't looked at before. Still nothing: the console doesn't ask your DNS server. Look at the DNS settings of its network, and at the address in your rule |
| `508` in the log | The DNS servers in the options send `img.tinfoil.io` back to the app. Use `1.1.1.1` and `9.9.9.9` |
| `502` or `504` on every line | Home Assistant can't reach the DNS servers in the options, or Tinfoil's server is down |
| Home Assistant says that port 80 is in use, and the app does not start | [Port 80 is taken](#port-80-is-taken) |
| The website tinfoil.io has no pictures | Your rule counts for every device. Use the one that is only for the console |
