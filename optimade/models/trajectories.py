"""Models for the experimental `trajectories` entry type (OPTIMADE v1.3)."""

from typing import Annotated, Any, Literal

from pydantic import Field

from optimade.models.entries import EntryResource, EntryResourceAttributes
from optimade.models.structures import (
    Species,
    StructureFeatures,
    Vector3D,
    Vector3D_unknown,
)
from optimade.models.utils import OptimadeField, StrictField, SupportLevel

__all__ = (
    "TRAJECTORY_LIST_AXES",
    "TrajectoryResourceAttributes",
    "TrajectoryResource",
)

TRAJECTORY_LIST_AXES: dict[str, tuple[str, ...]] = {
    "reference_frames": ("dim_trajectory_reference_frames",),
    "structure_features": ("dim_frames", "dim_features"),
    "lattice_vectors": ("dim_frames", "dim_lattice", "dim_spatial"),
    "cartesian_site_positions": ("dim_frames", "dim_sites", "dim_spatial"),
    "species_at_sites": ("dim_frames", "dim_sites"),
    "species": ("dim_frames", "dim_species"),
    "dimension_types": ("dim_frames", "dim_lattice"),
    "nperiodic_dimensions": ("dim_frames",),
    "nsites": ("dim_frames",),
}
"""The dimension names of the list properties of a trajectory, outermost first,
as declared by the property definitions of OPTIMADE v1.3."""


def _per_frame(description: str, support: SupportLevel) -> Any:
    """The field of a structures property that holds one item per frame."""
    return OptimadeField(
        description=f"{description}\n\nOne item per frame, along the dimension `dim_frames`.",
        support=support,
        queryable=SupportLevel.OPTIONAL,
        sortable=False,
    )


class TrajectoryResourceAttributes(EntryResourceAttributes):
    """The attributes of a trajectory: an ordered sequence of structures, its
    frames. Each structures property gains a leading `dim_frames` axis."""

    nframes: Annotated[
        int,
        OptimadeField(
            description="The number of frames in the trajectory, i.e., the length of the dimension `dim_frames`.",
            support=SupportLevel.MUST,
            queryable=SupportLevel.MUST,
            ge=1,
        ),
    ]

    reference_frames: Annotated[
        list[Annotated[int, Field(ge=0)]] | None,
        OptimadeField(
            description="The indexes of a set of frames that are representative of the trajectory, each between 0 and `nframes - 1`.",
            support=SupportLevel.OPTIONAL,
            queryable=SupportLevel.OPTIONAL,
            sortable=False,
        ),
    ] = None

    structure_features: Annotated[
        list[list[StructureFeatures]],
        _per_frame(
            "The special features used by each frame, as `structure_features` of a structure.",
            SupportLevel.MUST,
        ),
    ]

    lattice_vectors: Annotated[
        list[Annotated[list[Vector3D_unknown], Field(min_length=3, max_length=3)]]
        | None,
        _per_frame(
            "The three lattice vectors of each frame in Cartesian coordinates, in ångström (Å).",
            SupportLevel.SHOULD,
        ),
    ] = None

    cartesian_site_positions: Annotated[
        list[list[Vector3D]] | None,
        _per_frame(
            "The Cartesian positions of the sites of each frame, in ångström (Å).",
            SupportLevel.SHOULD,
        ),
    ] = None

    species_at_sites: Annotated[
        list[list[str]] | None,
        _per_frame(
            "The name of the species at each site of each frame.",
            SupportLevel.SHOULD,
        ),
    ] = None

    species: Annotated[
        list[list[Species]] | None,
        _per_frame(
            "The species of the sites of each frame, as `species` of a structure.",
            SupportLevel.SHOULD,
        ),
    ] = None

    dimension_types: Annotated[
        list[Annotated[list[Literal[0, 1]], Field(min_length=3, max_length=3)]] | None,
        _per_frame(
            "Whether each lattice vector of each frame is periodic (1) or not (0).",
            SupportLevel.SHOULD,
        ),
    ] = None

    nperiodic_dimensions: Annotated[
        list[Annotated[int, Field(ge=0, le=3)]] | None,
        _per_frame(
            "The number of periodic dimensions of each frame.",
            SupportLevel.SHOULD,
        ),
    ] = None

    nsites: Annotated[
        list[Annotated[int, Field(ge=1)]] | None,
        _per_frame("The number of sites of each frame.", SupportLevel.SHOULD),
    ] = None


class TrajectoryResource(EntryResource):
    """Representing a trajectory (experimental)."""

    type: Annotated[
        Literal["trajectories"],
        StrictField(
            description="""The name of the type of an entry.

- **Type**: string.

- **Requirements/Conventions**:
    - **Support**: MUST be supported by all implementations, MUST NOT be `null`.
    - **Query**: MUST be a queryable property with support for all mandatory filter features.
    - **Response**: REQUIRED in the response.
    - MUST be an existing entry type.
    - The entry of type `<type>` and ID `<id>` MUST be returned in response to a request for `/<type>/<id>` under the versioned base URL.

- **Examples**:
    - `"trajectories"`""",
            pattern="^trajectories$",
            support=SupportLevel.MUST,
            queryable=SupportLevel.MUST,
        ),
    ] = "trajectories"

    attributes: TrajectoryResourceAttributes
