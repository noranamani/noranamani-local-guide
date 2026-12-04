"""Existing owner-issued Google Search Console verification, not an article."""

SEARCH_CONSOLE_ORIGIN = "https://harima-yorimichi.pages.dev"
SEARCH_CONSOLE_FILE = "google9f147e00b9e052c3.html"
# Same owner-issued file as the already verified sister site. Preserve its bytes.
SEARCH_CONSOLE_CONTENT = "google-site-verification: " + SEARCH_CONSOLE_FILE + "\n"


def verification_origin(site_url):
    return bool(site_url and site_url.rstrip("/") == SEARCH_CONSOLE_ORIGIN)
