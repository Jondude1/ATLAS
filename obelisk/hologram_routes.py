"""Hub endpoints the ghost boxes use to get a Gemini-made hologram sheet. Same trust as /atlas/ask-claude: tailnet only."""
import asyncio
import uuid

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

import gemini_holo

router = APIRouter()
JOBS: dict = {}
_ONE_AT_A_TIME = asyncio.Lock()  # one Gemini page at a time
MAX_JOBS = 40


class HoloReq(BaseModel):
    subject: str


async def _run(job_id: str, subject: str):
    job = JOBS[job_id]
    try:
        async with _ONE_AT_A_TIME:
            path = await gemini_holo.generate_sheet(subject)
        job.update(status="done", path=str(path))
    except gemini_holo.NotSignedIn as e:
        job.update(status="error", error=str(e), code="not_signed_in")
    except Exception as e:  # noqa: BLE001 - report anything to the phone, which falls back to the wireframe
        job.update(status="error", error=str(e)[:200], code="failed")


@router.post("/atlas/hologram")
async def start(req: HoloReq):
    subject = req.subject.strip()[:120]
    if not subject:
        raise HTTPException(400, "subject is empty")
    while len(JOBS) >= MAX_JOBS:
        JOBS.pop(next(iter(JOBS)))
    job_id = uuid.uuid4().hex[:12]
    hit = gemini_holo.cached(subject)
    JOBS[job_id] = {"status": "done", "path": str(hit)} if hit else {"status": "working"}
    if not hit:
        asyncio.create_task(_run(job_id, subject))
    return {"id": job_id}


@router.get("/atlas/hologram/{job_id}")
async def status(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "unknown job")
    return {"status": job["status"], "error": job.get("error", ""), "code": job.get("code", ""),
            "cols": gemini_holo.COLS, "rows": gemini_holo.ROWS}


@router.get("/atlas/hologram/{job_id}/sheet.png")
async def sheet(job_id: str):
    job = JOBS.get(job_id)
    if not job or job.get("status") != "done":
        raise HTTPException(404, "not ready")
    return FileResponse(job["path"], media_type="image/png")
