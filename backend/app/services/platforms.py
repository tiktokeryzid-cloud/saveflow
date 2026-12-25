"""55+ platform catalog. Support is provided by yt-dlp extractors;
actual availability depends on the site and yt-dlp version."""
from urllib.parse import urlparse

# (name, slug, category, [domains], features)
_RAW = [
    ("TikTok", "tiktok", "social", ["tiktok.com", "vm.tiktok.com", "vt.tiktok.com"], "No-watermark MP4, MP3, photo carousels"),
    ("YouTube", "youtube", "video", ["youtube.com", "youtu.be", "music.youtube.com"], "Up to 4K MP4, MP3 320k, Shorts, playlists, subtitles"),
    ("Facebook", "facebook", "social", ["facebook.com", "fb.watch", "fb.com"], "Videos, Reels, Watch, MP3"),
    ("Instagram", "instagram", "social", ["instagram.com"], "Reels, posts, carousels (public)"),
    ("X / Twitter", "twitter", "social", ["twitter.com", "x.com"], "HD MP4, GIFs"),
    ("Reddit", "reddit", "social", ["reddit.com", "v.redd.it"], "Videos with audio mux"),
    ("Pinterest", "pinterest", "social", ["pinterest.com", "pin.it"], "Video pins"),
    ("Threads", "threads", "social", ["threads.net", "threads.com"], "Public videos"),
    ("Snapchat Spotlight", "snapchat", "social", ["snapchat.com"], "Spotlight videos"),
    ("LinkedIn", "linkedin", "social", ["linkedin.com"], "Public post videos"),
    ("Likee", "likee", "social", ["likee.video", "likee.com"], "Short videos"),
    ("Kwai", "kwai", "social", ["kwai.com", "kw.ai"], "Short videos"),
    ("Douyin", "douyin", "social", ["douyin.com", "iesdouyin.com"], "Short videos"),
    ("VK", "vk", "social", ["vk.com", "vkvideo.ru"], "Videos"),
    ("OK.ru", "okru", "social", ["ok.ru"], "Videos"),
    ("Tumblr", "tumblr", "social", ["tumblr.com"], "Videos, audio posts"),
    ("9GAG", "9gag", "social", ["9gag.com"], "Clips"),
    ("Imgur", "imgur", "social", ["imgur.com"], "GIFs and videos"),
    ("Coub", "coub", "social", ["coub.com"], "Loops"),
    ("ShareChat", "sharechat", "social", ["sharechat.com"], "Short videos"),
    ("Moj", "moj", "social", ["mojapp.in"], "Short videos"),
    ("Josh", "josh", "social", ["myjosh.in"], "Short videos"),
    ("Chingari", "chingari", "social", ["chingari.io"], "Short videos"),
    ("Triller", "triller", "social", ["triller.co"], "Short videos"),
    ("Bluesky", "bluesky", "social", ["bsky.app"], "Post videos"),
    ("Vimeo", "vimeo", "video", ["vimeo.com"], "HD/4K where public"),
    ("Dailymotion", "dailymotion", "video", ["dailymotion.com", "dai.ly"], "Videos"),
    ("Twitch", "twitch", "video", ["twitch.tv", "clips.twitch.tv"], "Clips and VODs"),
    ("Rumble", "rumble", "video", ["rumble.com"], "Videos"),
    ("Kick", "kick", "video", ["kick.com"], "Clips and VODs"),
    ("Bilibili", "bilibili", "video", ["bilibili.com", "b23.tv"], "Videos"),
    ("Odysee", "odysee", "video", ["odysee.com"], "Videos"),
    ("BitChute", "bitchute", "video", ["bitchute.com"], "Videos"),
    ("PeerTube", "peertube", "video", ["peertube.tv"], "Federated instances"),
    ("Streamable", "streamable", "video", ["streamable.com"], "Clips"),
    ("Loom", "loom", "video", ["loom.com"], "Public recordings"),
    ("TED", "ted", "video", ["ted.com"], "Talks"),
    ("Rutube", "rutube", "video", ["rutube.ru"], "Videos"),
    ("Niconico", "niconico", "video", ["nicovideo.jp"], "Videos"),
    ("Archive.org", "archive", "video", ["archive.org"], "Public domain media"),
    ("Medal.tv", "medal", "video", ["medal.tv"], "Game clips"),
    ("Streamja", "streamja", "video", ["streamja.com"], "Clips"),
    ("Veoh", "veoh", "video", ["veoh.com"], "Videos"),
    ("Metacafe", "metacafe", "video", ["metacafe.com"], "Videos"),
    ("Flickr", "flickr", "video", ["flickr.com"], "Videos"),
    ("Wikimedia Commons", "wikimedia", "video", ["commons.wikimedia.org", "upload.wikimedia.org"], "Free media"),
    ("SoundCloud", "soundcloud", "audio", ["soundcloud.com"], "Tracks to MP3"),
    ("Mixcloud", "mixcloud", "audio", ["mixcloud.com"], "Mixes"),
    ("Bandcamp", "bandcamp", "audio", ["bandcamp.com"], "Tracks/albums"),
    ("Audiomack", "audiomack", "audio", ["audiomack.com"], "Tracks"),
    ("BandLab", "bandlab", "audio", ["bandlab.com"], "Tracks"),
    ("Hearthis.at", "hearthis", "audio", ["hearthis.at"], "Sets"),
    ("Podbean", "podbean", "audio", ["podbean.com"], "Podcasts"),
    ("Freesound", "freesound", "audio", ["freesound.org"], "Sound effects"),
    ("BBC", "bbc", "news", ["bbc.co.uk", "bbc.com"], "Public clips"),
    ("CNN", "cnn", "news", ["cnn.com"], "Public clips"),
    ("ESPN", "espn", "news", ["espn.com"], "Public clips"),
    ("Arte", "arte", "news", ["arte.tv"], "Public programmes"),
    ("FranceTV", "francetv", "news", ["france.tv"], "Public programmes"),
    ("CBC", "cbc", "news", ["cbc.ca"], "Public clips"),
    ("NBC", "nbc", "news", ["nbc.com", "nbcnews.com"], "Public clips"),
    ("Khan Academy", "khan", "news", ["khanacademy.org"], "Lesson videos"),
    ("Coursera", "coursera", "news", ["coursera.org"], "Public previews only"),
]

PLATFORMS = [
    {"name": n, "slug": s, "category": c, "domains": d, "features": f}
    for (n, s, c, d, f) in _RAW
]

_DOMAIN_MAP = {}
for p in PLATFORMS:
    for d in p["domains"]:
        _DOMAIN_MAP[d] = p


def detect_platform(url: str) -> dict | None:
    host = (urlparse(url).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if host in _DOMAIN_MAP:
        return _DOMAIN_MAP[host]
    for domain, platform in _DOMAIN_MAP.items():
        if host.endswith("." + domain):
            return platform
    return None
