"""Serve the built operator console (frontend/dist) at / (docs/backend_architecture.md §17).

Only when the build exists: files from dist as they are, any other path gets
index.html so the console's own routes (/drafts/5, /villages) survive a reload.
API, receipt pages and the API docs keep their own 404s.
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

RESERVED = ("api/", "r/", "docs", "redoc", "openapi.json")


def install(app: FastAPI, dist: Path) -> bool:
    """Mount the console if ``dist/index.html`` exists. Call after every other route."""
    index = dist / "index.html"
    if not index.is_file():
        return False
    root = dist.resolve()
    if (root / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=root / "assets"), name="console-assets")

    @app.get("/{path:path}", include_in_schema=False)
    def console(path: str) -> FileResponse:
        if path == "api" or path.startswith(RESERVED):
            raise HTTPException(404, "Not Found")
        if path:
            file = (root / path).resolve()
            if file.is_relative_to(root) and file.is_file():  # e.g. /favicon.svg; never outside dist
                return FileResponse(file)
        # The console's own routes; no-cache so a new build is picked up.
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    return True
