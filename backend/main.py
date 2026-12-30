from contextlib import asynccontextmanager,suppress
import asyncio
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from .config import Settings,ORIGINS
from .database import initialize,purge
from .routes import public,api
from .security import Guard,operator_key
from .services.machine import startup


def create_app(settings=Settings()):
    @asynccontextmanager
    async def lifespan(app):
        state = app.state
        state.settings = settings
        state.bundle,state.metrics = startup(settings.model)
        state.engine = initialize(settings.local)
        state.operator = operator_key(settings.local)
        state.sessions = {}

        async def clean():
            while True:
                await asyncio.sleep(60)
                await asyncio.to_thread(purge,state.engine)
        task = asyncio.create_task(clean())
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
            state.sessions.clear()
            state.engine.dispose()

    app = FastAPI(title="BEHAVIOR X · Local research demo",version="1.0",
                  description="Consent-based timing verification. No production access control or calibrated probabilities.",
                  lifespan=lifespan,swagger_ui_parameters={"persistAuthorization":False})
    app.add_middleware(Guard,settings=settings)
    app.add_middleware(CORSMiddleware,allow_origins=list(ORIGINS),
                       allow_methods=["GET","POST","DELETE"],allow_headers=["Authorization","Content-Type"])
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=["127.0.0.1","localhost"])

    @app.exception_handler(RequestValidationError)
    async def invalid(request,exc):
        return JSONResponse({"detail":"Invalid request. Check required fields, UUIDs and 11–256 integer millisecond pairs."},422)

    app.include_router(public)
    app.include_router(api)
    return app


app = create_app()
