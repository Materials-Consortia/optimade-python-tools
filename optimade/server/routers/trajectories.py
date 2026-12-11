from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request

from optimade.models import (
    TrajectoryResponseMany,
    TrajectoryResponseOne,
)
from optimade.server.config import ServerConfig
from optimade.server.query_params import EntryListingQueryParams, SingleEntryQueryParams
from optimade.server.routers.utils import get_entries, get_single_entry
from optimade.server.schemas import ERROR_RESPONSES

router = APIRouter(redirect_slashes=True)

CONFIG = ServerConfig()


@router.get(
    "/trajectories",
    response_model=TrajectoryResponseMany
    if CONFIG.validate_api_response
    else dict[str, Any],
    response_model_exclude_unset=True,
    tags=["Trajectories"],
    responses=ERROR_RESPONSES,
)
def get_trajectories(
    request: Request, params: Annotated[EntryListingQueryParams, Depends()]
) -> dict[str, Any]:
    trajectories_coll = request.app.state.entry_collections.get("trajectories")
    return get_entries(
        collection=trajectories_coll,
        request=request,
        params=params,
    )


@router.get(
    "/trajectories/{entry_id:path}",
    response_model=TrajectoryResponseOne
    if CONFIG.validate_api_response
    else dict[str, Any],
    response_model_exclude_unset=True,
    tags=["Trajectories"],
    responses=ERROR_RESPONSES,
)
def get_single_trajectory(
    request: Request,
    entry_id: str,
    params: Annotated[SingleEntryQueryParams, Depends()],
) -> dict[str, Any]:
    trajectories_coll = request.app.state.entry_collections.get("trajectories")
    return get_single_entry(
        collection=trajectories_coll,
        entry_id=entry_id,
        request=request,
        params=params,
    )
