#!/usr/bin/env python3
"""dataset-shutdowns.py — publish the internet shutdowns and outages dataset
(documentation/internet-shutdowns.md).

    python scripts/dataset-shutdowns.py   -> site/datasets/internet-shutdowns/ (table, dated CSV, changes CSV)
                                             and site/metadata/internet-shutdowns-metadata.csv

The Cyber incidents page with this dataset's columns, through dataset-cyber.py's `publish()`.
In the dataset navigation since 2026-12-17 as *Shutdowns & Outages* (Bill), and on the home page since 2026-12-21.
"""
import importlib.util, pathlib

_s = importlib.util.spec_from_file_location("dataset_cyber", pathlib.Path(__file__).resolve().parent / "dataset-cyber.py")
c = importlib.util.module_from_spec(_s)
_s.loader.exec_module(c)

NAME = "internet-shutdowns"
TITLE = "Internet shutdowns and outages"
COLS = ("country", "date", "place", "incident_type", "cause", "summary", "duration", "ordered_by")
FILTERS = ("country", "incident_type", "cause", "ordered_by", "extent", "status")
DETAIL = ("extent", "date_basis", "end_date", "status", "services", "confirmed_by", "effect", "response_type",
          "official_response", "source_urls", "last_updated", "incident_id")
METADATA = "../metadata/#internet-shutdowns-and-outages"


def template() -> str:
    t = c.template()
    start, end = t.index('<meta name="description"'), t.index('<link rel="canonical"')
    t = t[:start] + ('<meta name="description" content="Internet and phone shutdowns, social media blocks and network '
                     'outages in African countries in 2026: where, when, why and who ordered them. Searchable and '
                     'downloadable.">\n') + t[end:]
    for old, new in (
        ("<title>Cyber incidents in Africa", f"<title>{TITLE} in Africa"),
        ("/datasets/cyber-incidents/", f"/datasets/{NAME}/"),
        ("Africa &mdash; cyber incidents", "Africa &mdash; internet shutdowns and outages"),
        ("../metadata/#cyber-incidents", METADATA),
    ):
        t = c.swap(t, old, new)
    return t


def main() -> None:
    earlier = sum(r["date"] < "2026" for r in c.d.dl.read(NAME))
    c.publish(NAME, TITLE, "place", "Where", COLS, FILTERS, DETAIL, template(),
              ("Internet shutdowns", "Network outages", "Social media blocking"),
              f"Incidents starting each month ({earlier} more began before 2026)")


if __name__ == "__main__":
    main()
