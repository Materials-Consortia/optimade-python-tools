from optimade.models.trajectories import TRAJECTORY_LIST_AXES, TrajectoryResource
from optimade.server.mappers.entries import BaseResourceMapper

__all__ = ("TrajectoryMapper",)


class TrajectoryMapper(BaseResourceMapper):
    ENTRY_RESOURCE_CLASS = TrajectoryResource
    LIST_AXES = TRAJECTORY_LIST_AXES
