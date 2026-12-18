#!/usr/bin/python
"""HumOutcomes GDHO scraper"""

import logging
from datetime import UTC, datetime

from hdx.api.configuration import Configuration
from hdx.data.dataset import Dataset
from hdx.data.resource import Resource
from hdx.location.country import Country
from hdx.utilities.retriever import DownloadError, Retrieve

logger = logging.getLogger(__name__)


class Pipeline:
    def __init__(
        self,
        configuration: Configuration,
        retriever: Retrieve,
        tempdir: str,
        GDHO_API_KEY: str,
    ):
        self._configuration = configuration
        self._retriever = retriever
        self._tempdir = tempdir
        self._GDHO_API_KEY = GDHO_API_KEY
        self.data = {}
        self.metadata = {}

    def get_data(self, countries: list, current_year: int) -> list[str]:
        self.data["world"] = {"full": [], "latest": []}
        base_url = self._configuration["base_url"]
        years = range(self._configuration["min_year"], current_year + 1)
        year_exp = "&".join([f"year%5B{year}%5D={year}" for year in years])
        for country in countries:
            country_url = base_url.format(
                api_key=self._GDHO_API_KEY, year_exp=year_exp, iso2=country
            )
            try:
                json = self._retriever.download_json(
                    country_url, filename=f"gdho-{country.lower()}.json"
                )
            except DownloadError:
                logger.error(f"Could not download data for {country}")
                continue
            if len(json) == 0:
                continue
            self.data[country] = {"full": [], "latest": []}
            self.data[country]["full"] = json
            json_years = [int(j["Year"]) for j in json]
            max_year = max(json_years)
            min_year = min(json_years)
            self.metadata[country] = {"max_year": max_year, "min_year": min_year}
            for j in json:
                if j not in self.data["world"]["full"]:
                    self.data["world"]["full"].append(j)
                if j["Year"] == str(max_year):
                    self.data["world"]["latest"].append(j)
                    self.data[country]["latest"].append(j)
        max_years = [val["max_year"] for _, val in self.metadata.items()]
        min_years = [val["min_year"] for _, val in self.metadata.items()]
        self.metadata["world"] = {
            "max_year": max(max_years),
            "min_year": min(min_years),
        }

        return list(self.data.keys())

    def generate_dataset(self, iso2: str, today: datetime) -> Dataset | None:
        if iso2 == "world":
            iso3 = "global"
            country_name = "Global"
        else:
            iso3 = Country.get_iso3_from_iso2(iso2)
            country_name = Country.get_country_name_from_iso3(iso3)
        dataset = Dataset(
            {
                "name": f"gdho-{iso3.lower()}",
                "title": f"{country_name}: Database of Humanitarian Organisations",
            }
        )

        min_year = self.metadata[iso2]["min_year"]
        max_year = self.metadata[iso2]["max_year"]
        start_date = datetime(min_year, 1, 1, tzinfo=UTC)
        end_date = datetime(max_year, 12, 31, tzinfo=UTC)
        if end_date > today:
            end_date = today
        dataset.set_time_period(startdate=start_date, enddate=end_date)

        dataset.add_tags(self._configuration["tags"])

        if iso2 == "world":
            dataset.add_other_location(iso2)
        else:
            dataset.add_country_location(iso3)

        # Add resources
        for data_type in ["latest", "full"]:
            data = self.data[iso2][data_type]
            resource_name = f"{iso3}_gdho_{data_type}.csv"
            if data_type == "full":
                description = f"Database of Humanitarian Organisations from {min_year} to {max_year}"
            else:
                description = f"Database of Humanitarian Organisations for {max_year}"
            resource_data = {
                "name": resource_name,
                "description": description,
            }
            dataset.generate_resource(
                self._tempdir,
                resource_name,
                data,
                resource_data,
                list(data[0].keys()),
            )

        resource = Resource(
            {
                "name": "GDHO codebook 2025",
                "description": " ",
                "url": self._configuration["codebook_url"],
            }
        )
        resource.set_format("pdf")
        dataset.add_update_resource(resource)

        return dataset
