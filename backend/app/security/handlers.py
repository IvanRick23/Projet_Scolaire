from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

def register_exception_handlers(app):
    @app.exception_handler(StarletteHTTPException)
    async def custom_http_exception_handler(request: Request, exc: StarletteHTTPException):
        # Si le detail est déjà sous la forme {"erreur": ...}, on le renvoie directement
        if isinstance(exc.detail, dict) and "erreur" in exc.detail:
            return JSONResponse(status_code=exc.status_code, content=exc.detail)
        return JSONResponse(
            status_code=exc.status_code,
            content={"erreur": {"code": "erreur_requete", "message": str(exc.detail)}}
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={"erreur": {"code": "donnees_invalides", "message": "Les données envoyées sont invalides.", "details": exc.errors()}}
        )
