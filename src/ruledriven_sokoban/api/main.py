"""FastAPI application. Endpoints arrive with the MVP."""

from fastapi import FastAPI

from ruledriven_sokoban import __version__

app = FastAPI(title="Ruledriven Sokoban", version=__version__)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}
