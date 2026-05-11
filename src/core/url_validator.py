import yt_dlp
import re

class URLValidator:
    def __init__(self):
        # yt-dlp handles 1000+ sites, we just need to verify if it's a valid URL
        self.url_regex = re.compile(r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+')

    def validate(self, url: str):
        if not self.url_regex.match(url):
            return False, "Invalid URL format"
        try:
            # We can use yt-dlp to check if it's supported without downloading
            with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
                extractors = ydl.get_all_extractors()
                for ie in extractors:
                    if ie.suitable(url) and ie.IE_NAME != 'generic':
                        return True, ie.IE_NAME
            return True, "generic"
        except:
            return False, "Unsupported platform"

_validator = None
def get_validator():
    global _validator
    if not _validator: _validator = URLValidator()
    return _validator
