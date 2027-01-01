<p align="center"><img src="tinfoil_cache/logo.png" alt="Local Tinfoil Cache" width="420"></p>

# Local Tinfoil Cache for Home Assistant

Tinfoil shows every game with an icon, a banner and screenshots. They come from `img.tinfoil.io` and stay in a few files
on the SD card. An update of Tinfoil can empty these files, as 23.0 did with the ones of older versions, and then
everything has to be downloaded again.

This app keeps the pictures at home, on the machine that runs Home Assistant, and your console gets them from there. When
the app doesn't have a picture yet, it gets it from Tinfoil's server and keeps it for the next time.

- **Nothing to set on the console.** The DNS server of your home sends `img.tinfoil.io` to Home Assistant.
- **Away from home Tinfoil works as usual.** Another network has another DNS server, so there the console gets its
  pictures from Tinfoil's own server.
- **The pictures you have still come when Tinfoil's server is down.**
- **Your backups stay small.** The pictures are left out of them.

Only these pictures go through the app. Your games and your locations in Tinfoil have nothing to do with it.

## What you need

- **Home Assistant OS**, on a 64-bit machine.
- **A DNS server at home where you can add a rule of your own**, such as AdGuard Home or Pi-hole.
- **Free disk.** An icon has about 31 KB. A game with its banner and four screenshots has about 3.6 MB. The app never
  deletes a picture.

## Install

[![Add the repository to my Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FVecchete%2Fha-tinfoil-cache)

1. Press the button. Or open **Settings > Apps**, press **Install app**, choose **Repositories** in the menu at the top
   right, press **Add** and paste `https://github.com/Vecchete/ha-tinfoil-cache`.
2. Install **Local Tinfoil Cache** and start it. It needs port 80 of Home Assistant. When something else uses that port,
   read [Port 80 is taken](tinfoil_cache/DOCS.md#port-80-is-taken) first.
3. Send `img.tinfoil.io` to Home Assistant in your DNS server, as shown below.
4. Open Tinfoil and go to a game you haven't looked at before. The app's **Log** tab has a line for every picture, and
   says if it came from the cache or from Tinfoil.

In the examples `192.0.2.10` is Home Assistant and `192.0.2.20` is the console. Both need an address that never changes,
so reserve them in your router.

### AdGuard Home

Only for the console, which is the better way. Add this line under **Filters > Custom filtering rules**:

```text
||img.tinfoil.io^$client=192.0.2.20,dnsrewrite=NOERROR;A;192.0.2.10
```

For every device: **Filters > DNS rewrites**, **Add DNS rewrite**, `img.tinfoil.io` and `192.0.2.10`. The website
tinfoil.io then shows no pictures in the browsers of your home, because it asks over HTTPS and the app only speaks HTTP.

### Pi-hole

**Settings > Local DNS Records**, domain `img.tinfoil.io`, IP `192.0.2.10`. It counts for every device, with the same
effect on the website.

## More

The [documentation](tinfoil_cache/DOCS.md) explains the options, the log and what to do when something does not work.

This is not a project of Tinfoil or Nintendo. The heart in the icon is the sign of Tinfoil and belongs to its makers.
[MIT license](LICENSE).
