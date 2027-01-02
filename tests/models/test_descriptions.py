"""Regression tests for model/field descriptions updated from OPTIMADE v1.1 to v1.2."""

import json
from pathlib import Path

from optimade.models.entries import (
    EntryResource,
    EntryResourceAttributes,
)
from optimade.models.index_metadb import IndexRelationship
from optimade.models.links import LinksResourceAttributes
from optimade.models.optimade_json import (
    Implementation,
    Provider,
    ResponseMeta,
    Warnings,
)
from optimade.models.responses import ErrorResponse
from optimade.models.structures import (
    Assembly,
    Species,
    StructureResourceAttributes,
)


def test_structure_model_descriptions_match_v12_spec():
    """Verify structure model descriptions include v1.1->v1.2 clarifications and typo fixes."""
    orig_name_desc = Species.model_fields["original_name"].description or ""
    assert 'With regard to "source database"' in orig_name_desc
    assert "With regards to" not in orig_name_desc

    assembly_doc = Assembly.__doc__ or ""
    assert '"group_probabilities": [0.3, 0.7]' in assembly_doc
    assert '"group_probabilities:' not in assembly_doc
    assert "the second and third sites are either present together" in assembly_doc

    dim_desc = (
        StructureResourceAttributes.model_fields["dimension_types"].description or ""
    )
    assert (
        "List of three integers describing the periodicity of the boundaries of the unit cell."
        in dim_desc
    )
    assert "For each direction indicated by the three `lattice_vectors`" in dim_desc
    assert (
        "A nonperiodic structure, for example, for a single molecule: `[0, 0, 0]`"
        in dim_desc
    )
    assert (
        "A unit cell that is periodic in the direction of the third lattice vector, for example for a carbon nanotube: `[0, 0, 1]`"
        in dim_desc
    )
    assert (
        "For a 2D surface/slab, with a unit cell that is periodic in the direction of the first and third lattice vectors: `[1, 0, 1]`"
        in dim_desc
    )
    assert (
        "For a bulk 3D system with a unit cell that is periodic in all directions: `[1, 1, 1]`"
        in dim_desc
    )

    species_desc = StructureResourceAttributes.model_fields["species"].description or ""
    assert 'With regard to "source database"' in species_desc
    assert "With regards to" not in species_desc

    sas_desc = (
        StructureResourceAttributes.model_fields["species_at_sites"].description or ""
    )
    assert 'indicates that the first two sites contain the `"Ac"` species' in sas_desc
    assert "first two sites contains" not in sas_desc

    assemblies_desc = (
        StructureResourceAttributes.model_fields["assemblies"].description or ""
    )
    assert '"group_probabilities": [0.3, 0.7]' in assemblies_desc
    assert '"group_probabilities:' not in assemblies_desc
    assert "the second and third sites are either present together" in assemblies_desc
    assert "(or the case where it is present in two conformations)." in assemblies_desc
    assert "it it is" not in assemblies_desc


def test_entry_model_descriptions_match_v12_spec():
    """Verify entry model descriptions match v1.1->v1.2 spec changes."""
    immutable_desc = (
        EntryResourceAttributes.model_fields["immutable_id"].description or ""
    )
    assert "(e.g., a UUID)" in immutable_desc
    assert "an UUID" not in immutable_desc

    attrs_desc = EntryResource.model_fields["attributes"].description or ""
    assert "definition-provider-specific properties MUST include" in attrs_desc
    assert "(see section Namespace Prefixes)" in attrs_desc
    assert "Database-Provider-Specific Namespace Prefixes" not in attrs_desc

    rel_desc = EntryResource.model_fields["relationships"].description or ""
    assert (
        "[JSON:API Relationships](https://jsonapi.org/format/1.1/#document-resource-object-relationships)"
        in rel_desc
    )
    assert "JSON:API resource identifier object" in rel_desc
    assert (
        "All relationships to entries of the same entry type MUST be grouped into the same JSON:API relationship object"
        in rel_desc
    )


def test_optimade_json_and_response_descriptions_match_v12_spec():
    """Verify optimade_json and responses descriptions match v1.1->v1.2 spec changes."""
    assert "JSON:API error object" in (Warnings.__doc__ or "")

    prov_hp = Provider.model_fields["homepage"].description or ""
    assert "[JSON API link](http://jsonapi.org/format/1.1/#document-links)" in prov_hp
    assert "or as an object." in prov_hp
    assert "links object" not in prov_hp

    for field_name in ("homepage", "source_url", "issue_tracker"):
        desc = Implementation.model_fields[field_name].description or ""
        assert "[JSON API link](http://jsonapi.org/format/1.1/#document-links)" in desc
        assert "links object" not in desc

    meta_doc = ResponseMeta.__doc__ or ""
    assert (
        "[JSON:API meta member](https://jsonapi.org/format/1.1/#document-meta)"
        in meta_doc
    )
    assert "JSON:API meta objects" in meta_doc

    schema_desc = ResponseMeta.model_fields["optimade_schema"].description or ""
    assert (
        "[JSON:API links object](http://jsonapi.org/format/1.1/#document-links)"
        in schema_desc
    )
    assert "allow for alternative schema types." in schema_desc
    assert "allows for alternative" not in schema_desc
    assert "the client MUST NOT handle failures" in schema_desc
    assert "MUST not" not in schema_desc
    assert "describedby" in schema_desc

    warn_desc = ResponseMeta.model_fields["warnings"].description or ""
    assert (
        "[JSON:API error object](http://jsonapi.org/format/1.1/#error-objects)"
        in warn_desc
    )
    assert "representing an HTTP response status code" in warn_desc
    assert "representing a HTTP response status code" not in warn_desc

    err_desc = ErrorResponse.model_fields["errors"].description or ""
    assert "JSON:API error objects" in err_desc


def test_links_and_index_metadb_descriptions_match_v12_spec():
    """Verify links and index_metadb descriptions match v1.1->v1.2 spec changes."""
    for field_name in ("base_url", "homepage"):
        desc = LinksResourceAttributes.model_fields[field_name].description or ""
        assert desc.startswith("JSON API link,")
        assert "links object" not in desc

    idx_data_desc = IndexRelationship.model_fields["data"].description or ""
    assert (
        "[JSON:API resource linkage](http://jsonapi.org/format/1.1/#document-links)"
        in idx_data_desc
    )


def test_openapi_schemas_match_updated_descriptions(top_dir: Path):
    """Check the specific schema fields exposed by both server variants."""
    for filename in ("openapi.json", "index_openapi.json"):
        document = json.loads((top_dir / "openapi" / filename).read_text("utf-8"))
        schemas = document["components"]["schemas"]
        links = schemas["LinksResourceAttributes"]["properties"]
        for name in ("base_url", "homepage"):
            description = links[name]["description"]
            assert description.startswith("JSON API link,")
            assert description == LinksResourceAttributes.model_fields[name].description

        meta = schemas["ResponseMeta"]["properties"]
        assert "the client MUST NOT handle failures" in meta["schema"]["description"]
        assert "an HTTP response status code" in meta["warnings"]["description"]
        if filename == "index_openapi.json":
            data = schemas["IndexRelationship"]["properties"]["data"]
            assert "JSON:API resource linkage" in data["description"]
        else:
            fields = schemas["StructureResourceAttributes"]["properties"]
            assert "2D surface/slab" in fields["dimension_types"]["description"]
            sites = fields["species_at_sites"]["description"]
            assert "first two sites contain the" in sites
