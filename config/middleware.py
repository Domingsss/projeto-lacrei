import logging
from time import monotonic

logger = logging.getLogger("agenda.access")


def access_log(get_response):
    def middleware(request):
        start = monotonic()
        response = get_response(request)
        status = response.status_code
        route = getattr(request.resolver_match, "url_name", None)
        level = logging.INFO
        if status >= 500:
            level = logging.ERROR
        elif status >= 400:
            level = logging.WARNING

        logger.log(
            level,
            "metodo=%s rota=%s status=%d ms=%.1f",
            request.method,
            route,
            status,
            (monotonic() - start) * 1000,
        )
        response["Cache-Control"] = "no-store"
        return response

    return middleware
