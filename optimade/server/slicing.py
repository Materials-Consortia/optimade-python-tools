"""Slices of list properties: the `dimension_slices` query parameter of the
single-entry endpoints (OPTIMADE v1.3)."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from optimade.exceptions import BadRequest

__all__ = ("Slice", "parse_dimension_slices", "slice_entry", "take")

_SLICE_RE = re.compile(r"(_?[a-z][a-z0-9_]*)\[(\d*):(\d*):(\d*)\]")


@dataclass(frozen=True)
class Slice:
    """A slice along one dimension, as OPTIMADE defines it: `start` and `stop`
    are 0-based and both inclusive. `None` stands for a value the request left
    out: the first index, the last index, and a step of 1."""

    start: int | None = None
    stop: int | None = None
    step: int | None = None

    def indexes(self, length: int) -> range:
        """The indexes the slice selects in a list of `length` items. A stop
        beyond the last index selects up to the last index; a start beyond it
        selects nothing."""
        stop = length - 1 if self.stop is None else min(self.stop, length - 1)
        return range(self.start or 0, stop + 1, self.step or 1)

    def as_requested(self) -> dict[str, int]:
        """The slice as the request gave it, without the values left out."""
        requested = {"start": self.start, "stop": self.stop, "step": self.step}
        return {key: value for key, value in requested.items() if value is not None}


def parse_dimension_slices(value: str) -> dict[str, Slice]:
    """The slices of a `dimension_slices` value such as
    `dim_frames[:99:10],dim_sites[30:70:]`, by dimension name. An empty
    value holds no slices.

    Raises:
        BadRequest: An item is not of the form `<name>[<start>:<stop>:<step>]`,
            has a step of zero or a start after its stop, or repeats a
            dimension.
    """
    slices: dict[str, Slice] = {}
    for item in value.split(",") if value else []:
        match = _SLICE_RE.fullmatch(item)
        if not match:
            raise BadRequest(
                detail=f"`dimension_slices` item {item!r} is not of the form "
                "`<dimension name>[<start>:<stop>:<step>]`."
            )
        name = match.group(1)
        start, stop, step = (int(part) if part else None for part in match.groups()[1:])
        if step == 0:
            raise BadRequest(detail=f"The step of the slice {item!r} is zero.")
        if start is not None and stop is not None and start > stop:
            raise BadRequest(detail=f"The slice {item!r} starts after its stop.")
        if name in slices:
            raise BadRequest(
                detail=f"`dimension_slices` names the dimension {name!r} twice."
            )
        slices[name] = Slice(start, stop, step)
    return slices


def take(value: Any, axes: Sequence[str], slices: Mapping[str, Slice]) -> Any:
    """`value`, nested lists whose levels are the dimensions named by `axes`,
    cut along every dimension that `slices` names. A `None` at any level
    stays `None`."""
    if value is None or not any(name in slices for name in axes):
        return value
    name, *inner = axes
    items = value
    if name in slices:
        items = [value[index] for index in slices[name].indexes(len(value))]
    return [take(item, inner, slices) for item in items]


def _axis_lengths(value: Any, depth: int) -> list[int | None]:
    """The length of each of the `depth` outer levels of the nested lists
    `value`, read from the first item that is not `None` at each level."""
    lengths: list[int | None] = []
    for _ in range(depth):
        if not isinstance(value, list):
            lengths.append(None)
            continue
        lengths.append(len(value))
        value = next((item for item in value if item is not None), None)
    return lengths


def slice_entry(
    entry: dict[str, Any],
    list_axes: Mapping[str, Sequence[str]],
    slices: Mapping[str, Slice],
) -> None:
    """Cut the list properties of the resource object `entry` in place, and
    describe each of them in `meta.property_metadata.<property>.list_axes`.

    Arguments:
        entry: A resource object, with its properties under `attributes`.
        list_axes: The dimension names of each list property, outermost first.
        slices: The requested slices, by dimension name.

    """
    attributes = entry.get("attributes") or {}
    metadata: dict[str, Any] = {}
    for field, axes in list_axes.items():
        if field not in attributes:
            continue
        value = attributes[field]
        axes_metadata = []
        for name, length in zip(axes, _axis_lengths(value, len(axes))):
            axis: dict[str, Any] = {"dimension_name": name, "sliceable": True}
            if length is not None:
                axis["length"] = length
            if name in slices:
                axis["requested_slice"] = slices[name].as_requested()
            axes_metadata.append(axis)
        metadata[field] = {"list_axes": axes_metadata}
        attributes[field] = take(value, axes, slices)
    if metadata:
        meta = entry.get("meta") or {}
        meta["property_metadata"] = {**meta.get("property_metadata", {}), **metadata}
        entry["meta"] = meta
