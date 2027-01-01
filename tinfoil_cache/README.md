# Local Tinfoil Cache

Keeps the icons, banners and screenshots of Tinfoil on the machine that runs Home Assistant. When an update of Tinfoil
empties its picture files, your console gets everything back from home.

- Nothing to set on the console. The DNS server of your home sends `img.tinfoil.io` to this app.
- Away from home Tinfoil works as usual, with its own server.
- The pictures are left out of your backups.

After the start your DNS server needs one rule.
[How to add it](https://github.com/Vecchete/ha-tinfoil-cache#adguard-home) is shown for AdGuard Home and Pi-hole.
