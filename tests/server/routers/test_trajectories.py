import pytest

from optimade.models import TrajectoryResponseMany, TrajectoryResponseOne

from ..utils import RegularEndpointTests

# `traj_2` in the test data: 5 frames of 4 sites.
ALL_FRAMES = [
    [
        [0.652246, 0.652246, 0.652246],
        [0.652246, 1.152246, 0.652246],
        [0.652246, 1.652246, 0.652246],
        [0.652246, 2.152246, 0.652246],
    ],
    [
        [0.752246, 0.652246, 0.652246],
        [0.752246, 1.152246, 0.652246],
        [0.752246, 1.652246, 0.652246],
        [0.752246, 2.152246, 0.652246],
    ],
    [
        [0.852246, 0.652246, 0.652246],
        [0.852246, 1.152246, 0.652246],
        [0.852246, 1.652246, 0.652246],
        [0.852246, 2.152246, 0.652246],
    ],
    [
        [0.952246, 0.652246, 0.652246],
        [0.952246, 1.152246, 0.652246],
        [0.952246, 1.652246, 0.652246],
        [0.952246, 2.152246, 0.652246],
    ],
    [
        [1.052246, 0.652246, 0.652246],
        [1.052246, 1.152246, 0.652246],
        [1.052246, 1.652246, 0.652246],
        [1.052246, 2.152246, 0.652246],
    ],
]


class TestTrajectoriesEndpoint(RegularEndpointTests):
    """Tests for /trajectories"""

    request_str = "/trajectories"
    response_cls = TrajectoryResponseMany

    def test_trajectories_endpoint_data(self):
        assert self.json_response["meta"]["data_available"] == 2
        assert {
            entry["id"]: entry["attributes"]["nframes"]
            for entry in self.json_response["data"]
        } == {
            "traj_1": 3,
            "traj_2": 5,
        }


class TestSingleTrajectoryEndpoint(RegularEndpointTests):
    """Tests for /trajectories/<entry_id>"""

    test_id = "traj_2"
    request_str = f"/trajectories/{test_id}"
    response_cls = TrajectoryResponseOne

    def test_single_trajectory_endpoint_data(self):
        assert self.json_response["data"]["id"] == self.test_id
        assert self.json_response["data"]["type"] == "trajectories"
        assert self.json_response["data"]["attributes"]["nframes"] == 5
        assert (
            self.json_response["data"]["attributes"]["cartesian_site_positions"]
            == ALL_FRAMES
        )


@pytest.mark.parametrize(
    "dimension_slices, expected_positions, expected_list_axes",
    [
        (
            "",
            ALL_FRAMES,
            [
                {"dimension_name": "dim_frames", "sliceable": True, "length": 5},
                {"dimension_name": "dim_sites", "sliceable": True, "length": 4},
                {"dimension_name": "dim_spatial", "sliceable": True, "length": 3},
            ],
        ),
        (
            "dim_frames[1:4:2]",
            [
                [
                    [0.752246, 0.652246, 0.652246],
                    [0.752246, 1.152246, 0.652246],
                    [0.752246, 1.652246, 0.652246],
                    [0.752246, 2.152246, 0.652246],
                ],
                [
                    [0.952246, 0.652246, 0.652246],
                    [0.952246, 1.152246, 0.652246],
                    [0.952246, 1.652246, 0.652246],
                    [0.952246, 2.152246, 0.652246],
                ],
            ],
            [
                {
                    "dimension_name": "dim_frames",
                    "sliceable": True,
                    "length": 5,
                    "requested_slice": {"start": 1, "stop": 4, "step": 2},
                },
                {"dimension_name": "dim_sites", "sliceable": True, "length": 4},
                {"dimension_name": "dim_spatial", "sliceable": True, "length": 3},
            ],
        ),
        (
            "dim_frames[3::]",
            [
                [
                    [0.952246, 0.652246, 0.652246],
                    [0.952246, 1.152246, 0.652246],
                    [0.952246, 1.652246, 0.652246],
                    [0.952246, 2.152246, 0.652246],
                ],
                [
                    [1.052246, 0.652246, 0.652246],
                    [1.052246, 1.152246, 0.652246],
                    [1.052246, 1.652246, 0.652246],
                    [1.052246, 2.152246, 0.652246],
                ],
            ],
            [
                {
                    "dimension_name": "dim_frames",
                    "sliceable": True,
                    "length": 5,
                    "requested_slice": {"start": 3},
                },
                {"dimension_name": "dim_sites", "sliceable": True, "length": 4},
                {"dimension_name": "dim_spatial", "sliceable": True, "length": 3},
            ],
        ),
        (
            "dim_frames[::],dim_sites[3::]",
            [
                [[0.652246, 2.152246, 0.652246]],
                [[0.752246, 2.152246, 0.652246]],
                [[0.852246, 2.152246, 0.652246]],
                [[0.952246, 2.152246, 0.652246]],
                [[1.052246, 2.152246, 0.652246]],
            ],
            [
                {
                    "dimension_name": "dim_frames",
                    "sliceable": True,
                    "length": 5,
                    "requested_slice": {},
                },
                {
                    "dimension_name": "dim_sites",
                    "sliceable": True,
                    "length": 4,
                    "requested_slice": {"start": 3},
                },
                {"dimension_name": "dim_spatial", "sliceable": True, "length": 3},
            ],
        ),
        (
            "dim_frames[:1:],dim_sites[1:1:]",
            [
                [[0.652246, 1.152246, 0.652246]],
                [[0.752246, 1.152246, 0.652246]],
            ],
            [
                {
                    "dimension_name": "dim_frames",
                    "sliceable": True,
                    "length": 5,
                    "requested_slice": {"stop": 1},
                },
                {
                    "dimension_name": "dim_sites",
                    "sliceable": True,
                    "length": 4,
                    "requested_slice": {"start": 1, "stop": 1},
                },
                {"dimension_name": "dim_spatial", "sliceable": True, "length": 3},
            ],
        ),
        (
            "dim_frames[2:1000:]",
            [
                [
                    [0.852246, 0.652246, 0.652246],
                    [0.852246, 1.152246, 0.652246],
                    [0.852246, 1.652246, 0.652246],
                    [0.852246, 2.152246, 0.652246],
                ],
                [
                    [0.952246, 0.652246, 0.652246],
                    [0.952246, 1.152246, 0.652246],
                    [0.952246, 1.652246, 0.652246],
                    [0.952246, 2.152246, 0.652246],
                ],
                [
                    [1.052246, 0.652246, 0.652246],
                    [1.052246, 1.152246, 0.652246],
                    [1.052246, 1.652246, 0.652246],
                    [1.052246, 2.152246, 0.652246],
                ],
            ],
            [
                {
                    "dimension_name": "dim_frames",
                    "sliceable": True,
                    "length": 5,
                    "requested_slice": {"start": 2, "stop": 1000},
                },
                {"dimension_name": "dim_sites", "sliceable": True, "length": 4},
                {"dimension_name": "dim_spatial", "sliceable": True, "length": 3},
            ],
        ),
    ],
    ids=[
        "empty",
        "start-stop-step",
        "start-only",
        "all-defaults-and-sites",
        "frames-and-one-site",
        "stop-beyond-last-frame",
    ],
)
def test_dimension_slices(
    client, dimension_slices, expected_positions, expected_list_axes
):
    response = client.get(
        "/trajectories/traj_2?response_fields=cartesian_site_positions"
        f"&dimension_slices={dimension_slices}"
    )
    assert response.status_code == 200, response.json()
    data = response.json()["data"]
    assert data["attributes"]["cartesian_site_positions"] == expected_positions
    assert data["meta"]["property_metadata"] == {
        "cartesian_site_positions": {"list_axes": expected_list_axes}
    }


@pytest.mark.parametrize(
    "dimension_slices, expected_detail",
    [
        (
            "dim_frames[0:1]",
            "`dimension_slices` item 'dim_frames[0:1]' is not of the form `<dimension name>[<start>:<stop>:<step>]`.",
        ),
        ("dim_frames[::0]", "The step of the slice 'dim_frames[::0]' is zero."),
        ("dim_frames[4:2:]", "The slice 'dim_frames[4:2:]' starts after its stop."),
        (
            "dim_frames[-1::]",
            "`dimension_slices` item 'dim_frames[-1::]' is not of the form `<dimension name>[<start>:<stop>:<step>]`.",
        ),
        (
            "dim_frames[1::],dim_frames[2::]",
            "`dimension_slices` names the dimension 'dim_frames' twice.",
        ),
        (
            "dim_unknown[0::]",
            "`dimension_slices` names unknown dimension(s) ['dim_unknown'].",
        ),
        (
            "dim_frames[0::], dim_sites[0::]",
            "`dimension_slices` item ' dim_sites[0::]' is not of the form `<dimension name>[<start>:<stop>:<step>]`.",
        ),
    ],
    ids=[
        "two-components",
        "zero-step",
        "start-after-stop",
        "negative-start",
        "repeated-dimension",
        "unknown-dimension",
        "space-after-comma",
    ],
)
def test_bad_dimension_slices(check_error_response, dimension_slices, expected_detail):
    check_error_response(
        f"/trajectories/traj_2?dimension_slices={dimension_slices}",
        expected_status=400,
        expected_title="Bad Request",
        expected_detail=expected_detail,
    )


def test_dimension_slices_not_supported_on_structures(check_error_response):
    check_error_response(
        "/structures/mpf_1?dimension_slices=dim_sites[0::]",
        expected_status=501,
        expected_title="Not Implemented",
        expected_detail="`dimension_slices` is not supported for structures.",
    )


def test_trajectories_disabled():
    """Without `enable_trajectories`, neither `/trajectories` nor its entry
    type in `/info` are served."""
    from fastapi.testclient import TestClient

    from optimade.server.config import ServerConfig
    from optimade.server.create_app import create_app

    config = ServerConfig(enable_trajectories=False)
    client = TestClient(create_app(config))

    assert client.get("/v1/trajectories").status_code == 404
    assert client.get("/v1/info/trajectories").status_code == 404
    info = client.get("/v1/info").json()["data"]["attributes"]
    assert "trajectories" not in info["available_endpoints"]
    assert "trajectories" not in info["entry_types_by_format"]["json"]
