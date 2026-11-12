"""This module uses the reference test server to test the OPTIMADE client."""

import json
from functools import partial
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx2 as httpx
import pytest
import requests

from optimade.client.cli import _get
from optimade.server.config import ServerConfig, SupportedBackend

try:
    from optimade.client import OptimadeClient as OptimadeTestClient
except ImportError as exc:
    pytest.skip(str(exc), allow_module_level=True)


class OptimadeClient(OptimadeTestClient):
    """Wrapper to the base OptimadeClient that enables strict mode for testing."""

    __strict_async = True


TEST_URLS = [
    "https://example.com",
    "https://example.org",
    "https://optimade.fly.dev",
]
TEST_URL = TEST_URLS[0]

CONFIG = ServerConfig()


@pytest.mark.parametrize(
    "use_async",
    [True],
)
def test_client_endpoints(async_http_client, http_client, use_async):
    filter = ""

    cli = OptimadeClient(
        base_urls=[TEST_URL],
        use_async=use_async,
        http_client=async_http_client if use_async else http_client,
    )
    get_results = cli.get()
    assert get_results["structures"][filter][TEST_URL]["data"], get_results

    assert (
        get_results["structures"][filter][TEST_URL]["data"][0]["type"] == "structures"
    )

    get_results = cli.structures.get()
    assert get_results["structures"][filter][TEST_URL]["data"]
    assert (
        get_results["structures"][filter][TEST_URL]["data"][0]["type"] == "structures"
    )

    get_results = cli.references.get()
    assert get_results["references"][filter][TEST_URL]["data"]
    assert (
        get_results["references"][filter][TEST_URL]["data"][0]["type"] == "references"
    )

    get_results = cli.get()
    assert get_results["structures"][filter][TEST_URL]["data"]
    assert (
        get_results["structures"][filter][TEST_URL]["data"][0]["type"] == "structures"
    )

    count_results = cli.references.count()
    assert count_results["references"][filter][TEST_URL] > 0

    if use_async:
        cli._force_binary_search = True
        count_results_binary = cli.references.count()
        assert (
            count_results_binary["references"][filter][TEST_URL]
            == count_results["references"][filter][TEST_URL]
        )
        cli._force_binary_search = False

    filter = 'elements HAS "Ag"'
    count_results = cli.count(filter)
    assert count_results["structures"][filter][TEST_URL] > 0

    filter = 'elements HAS "Ac"'
    count_results = cli.count(filter)
    assert count_results["structures"][filter][TEST_URL] == 6

    if use_async:
        cli._force_binary_search = True
        filter = 'elements HAS "Ac"'
        count_results_binary = cli.count(filter)
        assert (
            count_results_binary["structures"][filter][TEST_URL]
            == count_results["structures"][filter][TEST_URL]
        )
        cli._force_binary_search = False

    count_results = cli.info.get()
    assert count_results["info"][""][TEST_URL]["data"]["type"] == "info"

    count_results = cli.info.structures.get()
    assert "properties" in count_results["info/structures"][""][TEST_URL]["data"]


@pytest.mark.parametrize("use_async", [True, False])
def test_filter_validation(async_http_client, http_client, use_async):
    cli = OptimadeClient(
        use_async=use_async,
        base_urls=TEST_URL,
        http_client=async_http_client if use_async else http_client,
    )
    with pytest.raises(Exception):
        cli.get("completely wrong filter")

    with pytest.raises(Exception):
        cli.get("elements HAS 'Ag'")


@pytest.mark.parametrize("use_async", [True, False])
def test_client_response_fields(async_http_client, http_client, use_async):
    cli = OptimadeClient(
        base_urls=[TEST_URL],
        use_async=use_async,
        http_client=async_http_client if use_async else http_client,
    )
    results = cli.get(response_fields=["chemical_formula_reduced"])
    for d in results["structures"][""][TEST_URL]["data"]:
        assert "chemical_formula_reduced" in d["attributes"]
        assert len(d["attributes"]) == 1

    results = cli.get(
        response_fields=["chemical_formula_reduced", "cartesian_site_positions"]
    )
    for d in results["structures"][""][TEST_URL]["data"]:
        assert "chemical_formula_reduced" in d["attributes"]
        assert "cartesian_site_positions" in d["attributes"]
        assert len(d["attributes"]) == 2


@pytest.mark.parametrize("use_async", [True, False])
def test_multiple_base_urls(async_http_client, http_client, use_async):
    cli = OptimadeClient(
        base_urls=TEST_URLS,
        use_async=use_async,
        http_client=async_http_client if use_async else http_client,
    )
    results = cli.get()
    count_results = cli.count()
    for url in TEST_URLS:
        assert len(results["structures"][""][url]["data"]) > 0
        assert (
            len(results["structures"][""][url]["data"])
            == count_results["structures"][""][url]
        )


@pytest.mark.parametrize("use_async", [True, False])
def test_include_exclude_providers(async_http_client, http_client, use_async):
    with pytest.raises(
        SystemExit,
        match="Unable to access any OPTIMADE base URLs. If you believe this is an error, try manually specifying some base URLs.",
    ):
        OptimadeClient(
            include_providers={"exmpl"},
            exclude_providers={"exmpl"},
            use_async=use_async,
            http_client=async_http_client if use_async else http_client,
        )

    with pytest.raises(
        RuntimeError,
        match="Cannot provide both a list of base URLs and included/excluded databases.",
    ):
        OptimadeClient(
            base_urls=TEST_URLS,
            include_providers={"exmpl"},
            use_async=use_async,
            http_client=async_http_client if use_async else http_client,
        )

    with pytest.raises(
        SystemExit,
        match="Unable to access any OPTIMADE base URLs. If you believe this is an error, try manually specifying some base URLs.",
    ):
        OptimadeClient(
            include_providers={"exmpl"},
            exclude_databases={"https://example.org/optimade"},
            use_async=use_async,
            http_client=async_http_client if use_async else http_client,
        )


@pytest.mark.parametrize("use_async", [True, False])
def test_client_sort(async_http_client, http_client, use_async):
    cli = OptimadeClient(
        base_urls=[TEST_URL],
        use_async=use_async,
        http_client=async_http_client if use_async else http_client,
    )
    results = cli.get(sort="last_modified")
    assert len(results["structures"][""][TEST_URL]["data"]) > 0


def test_client_url_encoding():
    """Check that the query parameters are URL-encoded, so that characters with a
    meaning in URLs (`+`, `&`, `#`) reach the server unchanged."""
    cli = OptimadeClient(base_urls=[TEST_URL])
    url = cli._build_url(
        TEST_URL,
        filter='chemical_formula_descriptive = "A+B&C#D"',
        response_fields=["id", "_exmpl_stability.gga_gga+u_r2scan"],
    )
    assert parse_qs(urlparse(url).query) == {
        "filter": ['chemical_formula_descriptive = "A+B&C#D"'],
        "response_fields": ["id,_exmpl_stability.gga_gga+u_r2scan"],
    }


@pytest.mark.xfail(
    CONFIG.database_backend == SupportedBackend.ELASTIC,
    reason="Elasticsearch implementation does not support nested provider fields.",
)
@pytest.mark.parametrize("use_async", [True, False])
def test_client_awkward_nested_provider_field(
    async_http_client, http_client, use_async
):
    """Check that the client can filter on a nested provider field with a `+`,
    which would be decoded as a space if not URL-encoded."""
    cli = OptimadeClient(
        base_urls=[TEST_URL],
        use_async=use_async,
        http_client=async_http_client if use_async else http_client,
    )
    filter = "_exmpl_stability.gga_gga+u_r2scan < 0"
    results = cli.get(filter)
    assert [d["id"] for d in results["structures"][filter][TEST_URL]["data"]] == [
        "mpf_3819"
    ]


@pytest.mark.parametrize("use_async", [True, False])
def test_command_line_client(async_http_client, http_client, use_async, capsys):
    args = dict(
        use_async=use_async,
        filter=['elements HAS "Ag"'],
        base_url=TEST_URLS,
        max_results_per_provider=100,
        output_file=None,
        count=False,
        response_fields=None,
        sort=None,
        silent=False,
        endpoint="structures",
        pretty_print=False,
        include_providers=None,
        list_properties=None,
        search_property=None,
        exclude_providers=None,
        exclude_databases=None,
        http_client=async_http_client if use_async else http_client,
        http_timeout=httpx.Timeout(2.0),
        verbosity=0,
        skip_ssl=False,
    )

    # Test multi-provider query
    _get(**args)
    captured = capsys.readouterr()
    assert 'Performing query structures/?filter=elements HAS "Ag"' in captured.err
    results = json.loads(captured.out)
    for url in TEST_URLS:
        assert len(results["structures"]['elements HAS "Ag"'][url]["data"]) == 11
        assert len(results["structures"]['elements HAS "Ag"'][url]["included"]) == 2
        assert len(results["structures"]['elements HAS "Ag"'][url]["links"]) == 2
        assert len(results["structures"]['elements HAS "Ag"'][url]["errors"]) == 0
        assert len(results["structures"]['elements HAS "Ag"'][url]["meta"]) > 0


@pytest.mark.parametrize("use_async", [True, False])
def test_command_line_client_silent(async_http_client, http_client, use_async, capsys):
    args = dict(
        use_async=use_async,
        filter=['elements HAS "Ag"'],
        base_url=TEST_URLS,
        max_results_per_provider=100,
        output_file=None,
        count=False,
        response_fields=None,
        sort=None,
        silent=True,
        endpoint="structures",
        pretty_print=False,
        list_properties=None,
        search_property=None,
        include_providers=None,
        exclude_providers=None,
        exclude_databases=None,
        http_client=async_http_client if use_async else http_client,
        http_timeout=httpx.Timeout(2.0),
        verbosity=0,
        skip_ssl=False,
    )

    # Test silent mode
    _get(**args)
    captured = capsys.readouterr()
    assert 'Performing query structures/?filter=elements HAS "Ag"' not in captured.err
    results = json.loads(captured.out)
    for url in TEST_URLS:
        assert len(results["structures"]['elements HAS "Ag"'][url]["data"]) == 11
        assert len(results["structures"]['elements HAS "Ag"'][url]["included"]) == 2
        assert len(results["structures"]['elements HAS "Ag"'][url]["links"]) == 2
        assert len(results["structures"]['elements HAS "Ag"'][url]["errors"]) == 0
        assert len(results["structures"]['elements HAS "Ag"'][url]["meta"]) > 0


@pytest.mark.parametrize("use_async", [True, False])
def test_command_line_client_multi_provider(
    async_http_client, http_client, use_async, capsys
):
    # Test multi-provider count
    args = dict(
        count=True,
        use_async=use_async,
        filter=['elements HAS "Ag"'],
        base_url=TEST_URLS,
        max_results_per_provider=100,
        output_file=None,
        response_fields=None,
        sort=None,
        silent=False,
        endpoint="structures",
        pretty_print=False,
        list_properties=None,
        search_property=None,
        include_providers=None,
        exclude_providers=None,
        exclude_databases=None,
        http_client=async_http_client if use_async else http_client,
        http_timeout=httpx.Timeout(2.0),
        verbosity=0,
        skip_ssl=False,
    )
    _get(**args)
    captured = capsys.readouterr()
    assert 'Counting results for structures/?filter=elements HAS "Ag"' in captured.err
    results = json.loads(captured.out)
    for url in TEST_URLS:
        assert results["structures"]['elements HAS "Ag"'][url] == 11
    args["count"] = False


@pytest.mark.parametrize("use_async", [True, False])
def test_command_line_client_write_to_file(
    async_http_client, http_client, use_async, capsys
):
    # Test writing to file
    args = dict(
        use_async=use_async,
        filter=['elements HAS "Ag"'],
        base_url=TEST_URLS,
        max_results_per_provider=100,
        output_file=None,
        count=False,
        response_fields=None,
        sort=None,
        silent=False,
        endpoint="structures",
        list_properties=None,
        search_property=None,
        pretty_print=False,
        include_providers=None,
        exclude_providers=None,
        exclude_databases=None,
        http_client=async_http_client if use_async else http_client,
        http_timeout=httpx.Timeout(2.0),
        verbosity=0,
        skip_ssl=False,
    )
    test_filename = "test-optimade-client.json"
    if Path(test_filename).is_file():
        Path(test_filename).unlink()
    args["output_file"] = test_filename
    _get(**args)
    captured = capsys.readouterr()
    assert 'Performing query structures/?filter=elements HAS "Ag"' in captured.err
    assert not captured.out
    assert Path(test_filename).is_file()
    with open(test_filename) as f:
        results = json.load(f)
    for url in TEST_URLS:
        assert len(results["structures"]['elements HAS "Ag"'][url]["data"]) == 11
        assert len(results["structures"]['elements HAS "Ag"'][url]["included"]) == 2
        assert len(results["structures"]['elements HAS "Ag"'][url]["links"]) == 2
        assert len(results["structures"]['elements HAS "Ag"'][url]["errors"]) == 0
        assert len(results["structures"]['elements HAS "Ag"'][url]["meta"]) > 0
    Path(test_filename).unlink()


@pytest.mark.parametrize("use_async", [True, False])
def test_strict_async(async_http_client, http_client, use_async):
    with pytest.raises(RuntimeError):
        _ = OptimadeClient(
            base_urls=TEST_URLS,
            use_async=use_async,
            http_client=http_client if use_async else async_http_client,
        )


@pytest.mark.parametrize("use_async", [True, False])
def test_client_global_data_callback(async_http_client, http_client, use_async):
    container: dict[str, str] = {}

    def global_database_callback(_: str, results: dict):
        """A test callback that creates a flat dictionary of results via global state"""

        for structure in results["data"]:
            container[structure["id"]] = structure["attributes"][
                "chemical_formula_reduced"
            ]

        return None

    cli = OptimadeClient(
        base_urls=[TEST_URL],
        use_async=use_async,
        http_client=async_http_client if use_async else http_client,
        callbacks=[global_database_callback],
    )

    cli.get(response_fields=["chemical_formula_reduced"])

    assert len(container) == 17


@pytest.mark.parametrize("use_async", [True, False])
def test_client_page_skip_callback(async_http_client, http_client, use_async):
    def page_skip_callback(_: str, results: dict) -> dict | None:
        """A test callback that skips to the final page of results."""
        if len(results["data"]) > 16:
            return {"next": f"{TEST_URL}/structures?page_offset=16"}
        return None

    cli = OptimadeClient(
        base_urls=[TEST_URL],
        use_async=use_async,
        http_client=async_http_client if use_async else http_client,
        callbacks=[page_skip_callback],
    )

    results = cli.get(response_fields=["chemical_formula_reduced"])

    # callback will skip to final page after first query and add duplicate of final result
    assert len(results["structures"][""][TEST_URL]["data"]) == 18


@pytest.mark.parametrize("use_async", [True, False])
def test_client_mutable_data_callback(async_http_client, http_client, use_async):
    container: dict[str, str] = {}

    def mutable_database_callback(
        _: str, results: dict, db: dict[str, str] | None = None
    ) -> None:
        """A test callback that creates a flat dictionary of results via mutable args."""

        if db is None:
            return

        for structure in results["data"]:
            db[structure["id"]] = structure["attributes"]["chemical_formula_reduced"]

    cli = OptimadeClient(
        base_urls=[TEST_URL],
        use_async=use_async,
        http_client=async_http_client if use_async else http_client,
        callbacks=[partial(mutable_database_callback, db=container)],
    )

    cli.get(response_fields=["chemical_formula_reduced"])

    assert len(container) == 17


@pytest.mark.parametrize("use_async", [True, False])
def test_client_asynchronous_write_callback(
    async_http_client, http_client, use_async, tmp_path
):
    def write_to_file(_: str, results: dict):
        """A test callback that creates a flat dictionary of results via global state"""

        with open(tmp_path / "formulae.csv", "a") as f:
            for structure in results["data"]:
                f.write(
                    f"\n{structure['id']}, {structure['attributes']['chemical_formula_reduced']}"
                )

        return None

    cli = OptimadeClient(
        base_urls=TEST_URLS,
        use_async=use_async,
        http_client=async_http_client if use_async else http_client,
        callbacks=[write_to_file],
    )

    cli.__strict_async = True

    cli.get(response_fields=["chemical_formula_reduced"])

    with open(tmp_path / "formulae.csv") as f:
        lines = f.readlines()

    assert len(lines) == 17 * len(TEST_URLS) + 1


@pytest.mark.parametrize("use_async", [True, False])
def test_list_properties(
    async_http_client,
    http_client,
    use_async,
):
    cli = OptimadeClient(
        base_urls=TEST_URLS,
        use_async=use_async,
        http_client=async_http_client if use_async else http_client,
    )

    cli.__strict_async = True

    results = cli.list_properties("structures")
    assert set(results) == set(TEST_URLS)
    for database in results:
        assert len(results[database]) == 33, str(results[database])

    results = cli.search_property("site", "structures")
    assert set(results) == set(TEST_URLS)
    for database in results:
        assert results[database] == [
            "cartesian_site_positions",
            "fractional_site_positions",
            "site_coordinate_span",
            "site_coordinate_span_description",
            "nsites",
            "species_at_sites",
        ]


@pytest.mark.parametrize("use_async", [True, False])
def test_list_properties_failed_database(
    async_http_client,
    http_client,
    use_async,
):
    """Test that a database that cannot be reached is left out of the results,
    rather than breaking the property listing for all databases."""
    failing_url = TEST_URLS[1]

    class SyncClient(http_client):
        def request(self, method, url, *args, **kwargs):
            if str(url).startswith(failing_url):
                raise requests.ConnectionError(f"Could not connect to {url}")
            return super().request(method, url, *args, **kwargs)

    class AsyncClient(async_http_client):
        async def request(self, method, url, **kwargs):
            if str(url).startswith(failing_url):
                raise httpx.ConnectError(f"Could not connect to {url}")
            return await super().request(method, url, **kwargs)

    cli = OptimadeClient(
        base_urls=TEST_URLS,
        use_async=use_async,
        http_client=AsyncClient if use_async else SyncClient,
    )

    results = cli.list_properties("structures")
    assert set(results) == set(TEST_URLS) - {failing_url}
    for database in results:
        assert len(results[database]) == 33, str(results[database])


@pytest.mark.parametrize("use_async", [True, False])
def test_search_property_multiple_entry_types(
    async_http_client,
    http_client,
    use_async,
):
    """Test that searching a second entry type lists its properties, that
    listing it does not discard the properties of the first entry type, and
    that property lists are not shared between clients."""
    cli = OptimadeClient(
        base_urls=[TEST_URL],
        use_async=use_async,
        http_client=async_http_client if use_async else http_client,
    )

    cli.list_properties("structures")
    assert cli.search_property("year", "references") == {TEST_URL: ["year"]}
    assert cli.search_property("nsites", "structures") == {TEST_URL: ["nsites"]}

    # Each client keeps its own property lists
    other_cli = OptimadeClient(
        base_urls=[TEST_URL],
        use_async=use_async,
        http_client=async_http_client if use_async else http_client,
    )
    assert not other_cli.property_lists


@pytest.mark.parametrize(
    "trial_counts", [1, 2] + [int(10 ** (9 * (1 + n) / 100)) for n in range(100)]
)
def test_binary_search_internals(trial_counts):
    """Test that the internal binary search algorithm converges to the correct value
    across a logspace (including edge cases 1 and 2) up to 10**9.

    """
    cli = OptimadeClient(
        base_urls=TEST_URLS,
    )
    max_attempts = 100
    attempts = 0
    window, probe = cli._update_probe_and_window()
    while attempts < max_attempts:
        if trial_counts > probe:
            below = True
        else:
            below = False
        window, probe = cli._update_probe_and_window(window, probe, below=below)
        if window[0] == window[1] == probe:
            assert window[0] == trial_counts, (
                "Binary search did not converge to the correct value."
            )
            break
        attempts += 1
    else:
        raise RuntimeError(
            f"Could not converge binary search for {trial_counts} in {max_attempts} attempts."
        )


def test_raw_get_one_sync(http_client):
    """Test the raw `get_one` method."""
    cli = OptimadeClient(
        base_urls=[TEST_URL],
        use_async=False,
        http_client=http_client,
        verbosity=10,
    )
    result = cli.get_one(
        endpoint="structures",
        filter='elements HAS "Ag"',
        base_url=TEST_URL,
        paginate=False,
        page_limit=10,
    )
    assert len(result[TEST_URL].data) == 10
    override = cli.get_one(
        endpoint="structures",
        filter='elements HAS "Ag"',
        base_url=TEST_URL,
        override_url='https://example.org/v1/structures?filter=elements HAS "Ag"&page_offset=10',
        paginate=False,
    )
    assert len(override[TEST_URL].data) == 1


@pytest.mark.asyncio
async def test_raw_get_one_async(async_http_client):
    """Test the raw `get_one` method."""
    cli = OptimadeClient(
        base_urls=[TEST_URL],
        http_client=async_http_client,
        use_async=True,
    )
    result = await cli.get_one_async(
        endpoint="structures",
        filter='elements HAS "Ag"',
        base_url=TEST_URL,
        paginate=False,
        page_limit=10,
    )
    assert len(result[TEST_URL].data) == 10
    override = await cli.get_one_async(
        endpoint="structures",
        filter='elements HAS "Ag"',
        base_url=TEST_URL,
        override_url='https://example.org/v1/structures?filter=elements HAS "Ag"&page_offset=10',
        paginate=False,
    )
    assert len(override[TEST_URL].data) == 1


@pytest.mark.asyncio
async def test_guardrail_async(async_http_client):
    """Test the upper limit on requests guard rail."""
    cli = OptimadeClient(
        base_urls=[TEST_URL],
        http_client=async_http_client,
        use_async=True,
    )
    cli.max_requests_per_provider = 1
    result = await cli.get_one_async(
        endpoint="structures", base_url=TEST_URL, filter="", page_limit=5, paginate=True
    )
    assert len(result[TEST_URL].errors) == 1
    assert "infinite" in result[TEST_URL].errors[0]


def test_guardrail_sync(http_client):
    """Test the upper limit on requests guard rail."""
    cli = OptimadeClient(
        base_urls=[TEST_URL],
        http_client=http_client,
        use_async=False,
    )
    cli.max_requests_per_provider = 1
    result = cli.get_one(
        endpoint="structures", base_url=TEST_URL, filter="", page_limit=5, paginate=True
    )
    assert len(result[TEST_URL].errors) == 1
    assert "infinite" in result[TEST_URL].errors[0]


def _always_too_many_requests(calls: list[str], monkeypatch):
    """Returns sync and async test HTTP clients that always respond with
    429 Too Many Requests, recording each requested URL in `calls`, and
    disables the client's wait between retries."""
    from .utils import AsyncHttpxTestClient, RequestsTestClient

    def too_many_requests(url):
        calls.append(url)
        # Fail loudly rather than hang if the retry limit is never reached
        if len(calls) > 50:
            raise ValueError("Retry limit was not respected")
        return httpx.Response(429, content=b"Too Many Requests")

    class SyncClient(RequestsTestClient):
        def request(self, method, url, *args, **kwargs):
            return too_many_requests(url)

    class AsyncClient(AsyncHttpxTestClient):
        async def request(self, method, url, **kwargs):
            return too_many_requests(url)

    async def no_sleep(*_):
        pass

    monkeypatch.setattr("optimade.client.client.time.sleep", lambda *_: None)
    monkeypatch.setattr("optimade.client.client.asyncio.sleep", no_sleep)

    return SyncClient, AsyncClient


@pytest.mark.asyncio
async def test_retry_limit_async(monkeypatch):
    """Test that a provider that always returns 429 is retried at most
    `max_attempts` times, rather than forever."""
    calls: list[str] = []
    _, async_client = _always_too_many_requests(calls, monkeypatch)
    cli = OptimadeClient(
        base_urls=[TEST_URL],
        http_client=async_client,
        use_async=True,
        max_attempts=2,
    )
    result = await cli.get_one_async(
        endpoint="structures", base_url=TEST_URL, filter=""
    )
    assert len(calls) == cli.max_attempts + 1
    assert len(result[TEST_URL].errors) == 1
    assert "Exceeded maximum number of retries" in result[TEST_URL].errors[0]


def test_retry_limit_sync(monkeypatch):
    """Test that a provider that always returns 429 is retried at most
    `max_attempts` times, rather than forever."""
    calls: list[str] = []
    sync_client, _ = _always_too_many_requests(calls, monkeypatch)
    cli = OptimadeClient(
        base_urls=[TEST_URL],
        http_client=sync_client,
        use_async=False,
        max_attempts=2,
    )
    result = cli.get_one(endpoint="structures", base_url=TEST_URL, filter="")
    assert len(calls) == cli.max_attempts + 1
    assert len(result[TEST_URL].errors) == 1
    assert "Exceeded maximum number of retries" in result[TEST_URL].errors[0]
