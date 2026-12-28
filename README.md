# Personal IPTV

Filtered public stream metadata from [IPTV-org](https://github.com/iptv-org/api). English, Russian, and Spanish channels from Spain; language and category intersections. Adult-rated channels remain separately grouped. Checks stream bytes, keeps up to one working stream per channel per language, prefers HD. No content is hosted or retransmitted. A successful check does not guarantee playback from another location or device.

Run `python generate.py` to refresh `playlist.m3u` and `status.json`. The scheduled workflow runs daily at 04:17 UTC.
