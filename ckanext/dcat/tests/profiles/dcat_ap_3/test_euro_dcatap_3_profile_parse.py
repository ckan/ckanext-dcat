import pytest
from rdflib import BNode, Graph, Literal, URIRef
from rdflib.namespace import RDF

from ckan.tests.helpers import call_action

from ckanext.dcat.processors import RDFParser
from ckanext.dcat.profiles import DCAT, DCT, XSD
from ckanext.dcat.tests.utils import BaseParseTest


@pytest.mark.usefixtures("with_plugins", "clean_db")
@pytest.mark.ckan_config("ckan.plugins", "dcat scheming_datasets")
@pytest.mark.ckan_config(
    "scheming.dataset_schemas", "ckanext.dcat.schemas:dcat_ap_full.yaml"
)
@pytest.mark.ckan_config(
    "scheming.presets",
    "ckanext.scheming:presets.json ckanext.dcat.schemas:presets.yaml",
)
@pytest.mark.ckan_config("ckanext.dcat.rdf.profiles", "euro_dcat_ap_3")
class TestSchemingParseSupport(BaseParseTest):
    def test_e2e_dcat_to_ckan(self):
        """
        Parse a DCAT RDF graph into a CKAN dataset dict, create a dataset with
        package_create and check that all expected fields are there
        """
        contents = self._get_file_contents("dcat/dataset.rdf")

        p = RDFParser()

        p.parse(contents)

        datasets = [d for d in p.datasets()]

        assert len(datasets) == 1

        dataset_dict = datasets[0]

        dataset_dict["name"] = "test-dcat-1"
        dataset = call_action("package_create", **dataset_dict)

        # Core fields

        assert dataset["title"] == "Zimbabwe Regional Geochemical Survey."
        assert (
            dataset["notes"]
            == "During the period 1982-86 a team of geologists from the British Geological Survey ..."
        )
        assert dataset["url"] == "http://dataset.info.org"
        assert dataset["version"] == "2.3"
        assert dataset["license_id"] == "cc-nc"
        assert sorted([t["name"] for t in dataset["tags"]]) == [
            "exploration",
            "geochemistry",
            "geology",
        ]

        # Standard fields
        assert dataset["version_notes"] == "New schema added"
        assert dataset["identifier"] == u"9df8df51-63db-37a8-e044-0003ba9b0d98"
        assert dataset["frequency"] == "http://purl.org/cld/freq/daily"
        assert dataset["access_rights"] == "public"
        assert dataset["provenance"] == "Some statement about provenance"
        assert dataset["dcat_type"] == "test-type"

        assert dataset["issued"] == u"2012-05-10"
        assert dataset["modified"] == u"2012-05-10T21:04:00"
        assert dataset["temporal_resolution"] == "PT15M"
        assert dataset["spatial_resolution_in_meters"] == "1.5"

        # List fields
        assert sorted(dataset["conforms_to"]) == ["Standard 1", "Standard 2"]
        assert sorted(dataset["language"]) == ["ca", "en", "es"]
        assert sorted(dataset["theme"]) == [
            "Earth Sciences",
            "http://eurovoc.europa.eu/100142",
            "http://eurovoc.europa.eu/209065",
        ]
        assert sorted(dataset["alternate_identifier"]) == [
            "alternate-identifier-1",
            "alternate-identifier-2",
        ]
        assert sorted(dataset["documentation"]) == [
            "http://dataset.info.org/doc1",
            "http://dataset.info.org/doc2",
        ]

        assert sorted(dataset["is_referenced_by"]) == [
            "https://doi.org/10.1038/sdata.2018.22",
            "test_isreferencedby",
        ]
        assert sorted(dataset["applicable_legislation"]) == [
            "http://data.europa.eu/eli/reg_impl/2023/138/oj",
            "http://data.europa.eu/eli/reg_impl/2023/138/oj_alt",
        ]
        # Repeating subfields

        assert dataset["contact"][0]["name"] == "Point of Contact"
        assert dataset["contact"][0]["email"] == "contact@some.org"
        assert dataset["contact"][0]["url"] == "https://example.org"

        assert (
            dataset["publisher"][0]["name"] == "Publishing Organization for dataset 1"
        )
        assert dataset["publisher"][0]["email"] == "contact@some.org"
        assert dataset["publisher"][0]["url"] == "http://some.org"
        assert (
            dataset["publisher"][0]["type"]
            == "http://purl.org/adms/publishertype/NonProfitOrganisation"
        )
        assert dataset["temporal_coverage"][0]["start"] == "1905-03-01"
        assert dataset["temporal_coverage"][0]["end"] == "2013-01-05"

        resource = dataset["resources"][0]

        # Resources: core fields
        assert resource["url"] == "http://www.bgs.ac.uk/gbase/geochemcd/home.html"

        # Resources: standard fields
        assert resource["license"] == "http://creativecommons.org/licenses/by-nc/2.0/"
        assert resource["rights"] == "Some statement about rights"
        assert resource["issued"] == "2012-05-11"
        assert resource["modified"] == "2012-05-01T00:04:06"
        assert resource["temporal_resolution"] == "PT15M"
        assert resource["spatial_resolution_in_meters"] == 1.5
        assert resource["status"] == "http://purl.org/adms/status/Completed"
        assert resource["size"] == 12323
        assert (
            resource["availability"]
            == "http://publications.europa.eu/resource/authority/planned-availability/EXPERIMENTAL"
        )
        assert (
            resource["compress_format"]
            == "http://www.iana.org/assignments/media-types/application/gzip"
        )
        assert (
            resource["package_format"]
            == "http://publications.europa.eu/resource/authority/file-type/TAR"
        )

        assert resource["hash"] == "4304cf2e751e6053c90b1804c89c0ebb758f395a"
        assert (
            resource["hash_algorithm"]
            == "http://spdx.org/rdf/terms#checksumAlgorithm_sha1"
        )

        assert (
            resource["access_url"] == "http://www.bgs.ac.uk/gbase/geochemcd/home.html"
        )
        assert "download_url" not in resource

        # Resources: list fields
        assert sorted(resource["language"]) == ["ca", "en", "es"]
        assert sorted(resource["documentation"]) == [
            "http://dataset.info.org/distribution1/doc1",
            "http://dataset.info.org/distribution1/doc2",
        ]
        assert sorted(resource["conforms_to"]) == ["Standard 1", "Standard 2"]

        # Resources: repeating subfields
        assert resource["access_services"][0]["title"] == "Sparql-end Point"
        assert resource["access_services"][0]["endpoint_url"] == [
            "http://publications.europa.eu/webapi/rdf/sparql"
        ]

    def test_multiple_temporal_periods_are_parsed_into_temporal_coverage(self):
        g = Graph()

        dataset_ref = URIRef("http://example.com/datasets/temporal-multi")
        first_period = BNode()
        second_period = BNode()

        g.add((dataset_ref, RDF.type, DCAT.Dataset))
        g.add((dataset_ref, DCT.title, Literal("Dataset with multiple periods")))
        g.add((dataset_ref, DCT.description, Literal("Test dataset")))
        g.add((dataset_ref, DCT.temporal, first_period))
        g.add((dataset_ref, DCT.temporal, second_period))
        g.add(
            (
                first_period,
                DCAT.startDate,
                Literal("2021-01-01T00:00:00Z", datatype=XSD.dateTime),
            )
        )
        g.add(
            (
                first_period,
                DCAT.endDate,
                Literal("2021-12-31T00:00:00Z", datatype=XSD.dateTime),
            )
        )
        g.add(
            (
                second_period,
                DCAT.startDate,
                Literal("2022-01-01T00:00:00Z", datatype=XSD.dateTime),
            )
        )
        g.add(
            (
                second_period,
                DCAT.endDate,
                Literal("2022-12-31T00:00:00Z", datatype=XSD.dateTime),
            )
        )

        p = RDFParser()
        p.g = g

        datasets = [d for d in p.datasets()]

        assert len(datasets) == 1

        temporal_coverage = sorted(
            datasets[0]["temporal_coverage"], key=lambda item: item["start"]
        )

        assert temporal_coverage == [
            {
                "start": "2021-01-01T00:00:00+00:00",
                "end": "2021-12-31T00:00:00+00:00",
            },
            {
                "start": "2022-01-01T00:00:00+00:00",
                "end": "2022-12-31T00:00:00+00:00",
            },
        ]


LANGUAGE_SWE = "http://publications.europa.eu/resource/authority/language/SWE"
LANGUAGE_ENG = "http://publications.europa.eu/resource/authority/language/ENG"
THEME_ENVI = "http://publications.europa.eu/resource/authority/data-theme/ENVI"


@pytest.mark.usefixtures("with_plugins", "clean_db")
@pytest.mark.ckan_config("ckan.plugins", "dcat scheming_datasets")
@pytest.mark.ckan_config(
    "scheming.dataset_schemas", "ckanext.dcat.tests:schemas/multiple_choice.yaml"
)
@pytest.mark.ckan_config(
    "scheming.presets",
    "ckanext.scheming:presets.json ckanext.dcat.schemas:presets.yaml",
)
@pytest.mark.ckan_config("ckanext.dcat.rdf.profiles", "euro_dcat_ap_3")
class TestSchemingMultipleChoiceParseSupport(BaseParseTest):
    def _parse_dataset(self):
        g = Graph()

        dataset_ref = URIRef("http://example.org/datasets/1")
        distribution_ref = URIRef("http://example.org/datasets/1/ds/1")

        g.add((dataset_ref, RDF.type, DCAT.Dataset))
        g.add((dataset_ref, DCT.title, Literal("Test dataset")))
        g.add((dataset_ref, DCT.language, URIRef(LANGUAGE_SWE)))
        g.add((dataset_ref, DCT.language, URIRef(LANGUAGE_ENG)))
        g.add((dataset_ref, DCAT.theme, URIRef(THEME_ENVI)))
        g.add((dataset_ref, DCAT.version, Literal("2023")))

        g.add((dataset_ref, DCAT.distribution, distribution_ref))
        g.add((distribution_ref, RDF.type, DCAT.Distribution))
        g.add(
            (distribution_ref, DCAT.accessURL, URIRef("http://example.org/data.csv"))
        )
        g.add((distribution_ref, DCT.language, URIRef(LANGUAGE_SWE)))

        p = RDFParser()
        p.g = g

        datasets = [d for d in p.datasets()]

        assert len(datasets) == 1

        return datasets[0]

    def test_multiple_choice_fields_are_parsed_as_lists(self):
        dataset_dict = self._parse_dataset()

        # Validators coming from the preset
        assert sorted(dataset_dict["language"]) == [LANGUAGE_ENG, LANGUAGE_SWE]
        # Validators defined explicitly in the field
        assert dataset_dict["theme"] == [THEME_ENVI]
        # Resource fields
        assert dataset_dict["resources"][0]["language"] == [LANGUAGE_SWE]

    def test_multiple_choice_field_single_value_is_not_decoded(self):
        dataset_dict = self._parse_dataset()

        # Not a JSON list, it should be left untouched for the validators
        # to deal with it
        assert dataset_dict["version"] == "2023"

    def test_e2e_multiple_choice_dcat_to_ckan(self):
        dataset_dict = self._parse_dataset()

        dataset_dict["name"] = "test-dcat-multiple-choice"

        dataset = call_action("package_create", **dataset_dict)

        assert sorted(dataset["language"]) == [LANGUAGE_ENG, LANGUAGE_SWE]
        assert dataset["theme"] == [THEME_ENVI]
        assert dataset["version"] == ["2023"]
        assert dataset["resources"][0]["language"] == [LANGUAGE_SWE]
