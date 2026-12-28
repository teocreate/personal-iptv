# Personal IPTV

Filtered public stream metadata from [IPTV-org](https://github.com/iptv-org/api). English, Russian, and Spanish channels from Spain; language and category intersections. Adult-rated channels remain separately grouped. Checks stream bytes, keeps up to one working stream per channel per language, prefers HD. No content is hosted or retransmitted. A successful check does not guarantee playback from another location or device.

Run `python generate.py` to refresh `playlist.m3u` and `status.json`. The scheduled workflow runs daily at 04:17 UTC.

## Regional labels

[US], [UK], etc. indicate declared broadcast markets, not confirmed access requirements. [GEO US] means the upstream stream is explicitly marked Geo-blocked; the country is inferred from its broadcast metadata, not independently tested. A question mark indicates channel origin only. INT means international broadcast area, not guaranteed worldwide access. The original tvg-id and tvg-name remain unchanged.

