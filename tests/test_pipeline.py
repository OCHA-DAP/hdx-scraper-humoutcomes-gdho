from datetime import UTC, datetime
from os.path import join

from hdx.utilities.compare import assert_files_same
from hdx.utilities.downloader import Download
from hdx.utilities.path import temp_dir
from hdx.utilities.retriever import Retrieve

from hdx.scraper.humoutcomes_gdho.pipeline import Pipeline


class TestPipeline:
    def test_pipeline(self, configuration, fixtures_dir, input_dir, config_dir):
        with temp_dir(
            "TestHumOutcomesGDHO",
            delete_on_success=True,
            delete_on_failure=False,
        ) as tempdir:
            with Download(user_agent="test") as downloader:
                retriever = Retrieve(
                    downloader=downloader,
                    fallback_dir=tempdir,
                    saved_dir=input_dir,
                    temp_dir=tempdir,
                    save=False,
                    use_saved=True,
                )

                pipeline = Pipeline(configuration, retriever, tempdir, "")
                countries_to_upload = pipeline.get_data(["AF", "AL", "AX", "DZ"], 2026)
                assert countries_to_upload == ["world", "AF", "AL", "DZ"]

                dataset = pipeline.generate_dataset(
                    "AF", datetime(2026, 1, 6, tzinfo=UTC)
                )
                dataset.update_from_yaml(
                    path=join(config_dir, "hdx_dataset_static.yaml")
                )
                assert dataset == {
                    "name": "gdho-afg",
                    "title": "Afghanistan: Database of Humanitarian Organisations",
                    "dataset_date": "[2007-01-01T00:00:00 TO 2025-12-31T23:59:59]",
                    "tags": [
                        {
                            "name": "operational capacity",
                            "vocabulary_id": "b891512e-9516-4bf5-962a-7a289772a2a1",
                        },
                        {
                            "name": "operational partners",
                            "vocabulary_id": "b891512e-9516-4bf5-962a-7a289772a2a1",
                        },
                        {
                            "name": "operational presence",
                            "vocabulary_id": "b891512e-9516-4bf5-962a-7a289772a2a1",
                        },
                    ],
                    "groups": [{"name": "afg"}],
                    "license_id": "hdx-other",
                    "license_other": "Humanitarian Outcomes provides this data for non-commercial use by aid practitioners, policymakers, and researchers.",
                    "methodology": "Other",
                    "methodology_other": "Read more in the [codebook](https://humanitarianoutcomes.org/sites/default/files/2025-04/GDHO%20Public%20Codebook%202025.pdf).",
                    "caveats": "Because not all organisations make their operational data available, missing data are imputed using the GDHO’s imputation algorithm to extrapolate values. Read more in the [codebook](https://humanitarianoutcomes.org/sites/default/files/2025-04/GDHO%20Public%20Codebook%202025.pdf).",
                    "dataset_source": "GDHO",
                    "package_creator": "HDX Data Systems Team",
                    "private": False,
                    "maintainer": "04ab278e-6e97-4458-bae2-338f7fd8bace",
                    "owner_org": "awsd",
                    "data_update_frequency": 365,
                    "subnational": "0",
                    "notes": "Humanitarian Outcomes’ Global Database of Humanitarian Organisations (GDHO) is a compendium of organisations that provide aid in humanitarian crises.\n\nThe purpose of the GDHO is to compile basic information on humanitarian providers and the global deployment of their resources in order to measure and map the size, reach, and distribution of humanitarian presence and coverage.\n\nThe organisations include UN humanitarian agencies, the International Movement of the Red Cross and Red Crescent, and national and international non-governmental organisations (NGOs), and religious federations that work in emergencies. To maintain and update the database, Humanitarian Outcomes researchers gather this information from publicly available sources and directly from the organisations through information requests.\n",
                }

                resources = dataset.get_resources()
                assert resources == [
                    {
                        "name": "AFG_gdho_latest.csv",
                        "description": "Database of Humanitarian Organisations for 2025",
                        "format": "csv",
                    },
                    {
                        "name": "AFG_gdho_full.csv",
                        "description": "Database of Humanitarian Organisations from 2007 to 2025",
                        "format": "csv",
                    },
                    {
                        "name": "GDHO codebook 2025",
                        "description": " ",
                        "url": "https://humanitarianoutcomes.org/GDHO_codebook_2025",
                        "format": "pdf",
                    },
                ]

                file = "AFG_gdho_latest.csv"
                assert_files_same(join(fixtures_dir, file), join(tempdir, file))

                file = "AFG_gdho_full.csv"
                assert_files_same(join(fixtures_dir, file), join(tempdir, file))
