import time, logging
from fastapi import Request
logger = logging.getLogger("appointment_api")

async def request_logging(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    logger.info("%s %s -> %s (%.3f ms)", request.method, request.url.path, response.status_code, (time.perf_counter()-started)*1000)
    return response
