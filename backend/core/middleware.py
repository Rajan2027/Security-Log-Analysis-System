"""Response security headers for API responses.

The single-page app's own CSP is set by the web (reverse proxy) layer.
"""


class SecurityHeadersMiddleware:
    HEADERS = {
        # An API response never needs to load or run anything.
        "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
        "Cross-Origin-Opener-Policy": "same-origin",
        "Cross-Origin-Resource-Policy": "same-origin",
        # Responses can contain log data: do not let caches keep them.
        "Cache-Control": "no-store",
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        for name, value in self.HEADERS.items():
            response.headers.setdefault(name, value)
        return response
