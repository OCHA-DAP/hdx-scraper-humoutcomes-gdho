#!/usr/bin/python
"""HumOutcomes GDHO scraper"""

import logging
from datetime import datetime
from os.path import basename, join

from hdx.api.configuration import Configuration
from hdx.data.dataset import Dataset
from hdx.data.hdxobject import HDXError
from hdx.data.resource import Resource
from hdx.location.country import Country
from hdx.utilities.retriever import DownloadError, Retrieve
from pandas import read_csv

logger = logging.getLogger(__name__)


class Pipeline:
    def __init__(self, configuration: Configuration, retriever: Retrieve, tempdir: str):
        self._configuration = configuration
        self._retriever = retriever
        self._tempdir = tempdir
        self.data = {}

    def get_data(self, countries: list, current_year: int) -> None:
        base_url = self._configuration["base_url"]
        for country in countries:
            years = range(self._configuration["min_year"], current_year + 1)
            year_exp = "&".join([f"year%5B{year}%5D={year}" for year in years])
            country_url = base_url.format(year_exp=year_exp, iso2=country)
            try:
                csv_path = self._retriever.download_file(
                    country_url, filename=f"{country}.csv"
                )
            except DownloadError:
                logger.error(f"Could not download data for {country}")
                continue
            data = read_csv(csv_path, skiprows=1)
            data_path = join(self._tempdir, f"{country}_GDHO.csv")
            data.to_csv(data_path, index=False)
            self.data[country] = data_path
        return None

    def generate_dataset(self, iso2: str, today: datetime) -> Dataset | None:
        iso3 = Country.get_iso3_from_iso2(iso2)
        country_name = Country.get_country_name_from_iso3(iso3)

        # Dataset info
        dataset = Dataset(
            {
                "name": f"gdho-{iso3.lower()}",
                "title": f"{country_name}: Database of Humanitarian Organisations",
            }
        )

        dataset.set_time_period(startdate="2006-01-01", enddate=today)
        dataset.add_tags(self._configuration["tags"])

        try:
            dataset.add_country_location(iso3)
        except HDXError:
            logger.error(f"Couldn't find country {iso3}, skipping")
            return None

        # Add resources here
        csv_file = self.data[iso2]
        resource = Resource(
            {
                "name": basename(csv_file),
                "description": f"Organisations providing aid in {country_name} from 2006 to now.",
            }
        )
        resource.set_format("csv")
        resource.set_file_to_upload(csv_file)
        dataset.add_update_resource(resource)

        resource = Resource(
            {
                "name": "Codebook",
                "description": " ",
                "url": self._configuration["codebook_url"],
            }
        )
        resource.set_format("xlsx")
        dataset.add_update_resource(resource)

        return dataset
