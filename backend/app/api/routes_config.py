"""GET /api/config : laboratoires et gabarits disponibles pour l'interface."""
from fastapi import APIRouter

from .. import __version__

from ..core.config import get_profile, load_config

router = APIRouter(prefix="/api", tags=["config"])

PUBLIC_PROFILE_KEYS = ("width", "max_lines", "pad", "overflow", "encoding", "prefix", "block_size")


@router.get("/config")
def read_config():
    cfg = load_config()
    labs = [{"id": lab_id, "label": lab["label"], "default_profile": lab["default_profile"]}
            for lab_id, lab in cfg["labs"].items()]
    profiles = []
    for profile_id, raw in cfg["profiles"].items():
        profile = get_profile(cfg, profile_id)
        profiles.append({"id": profile_id, "label": raw.get("label", profile_id),
                         **{key: profile[key] for key in PUBLIC_PROFILE_KEYS}})
    return {"version": __version__, "labs": labs, "profiles": profiles}
