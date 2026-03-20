"""Module-to-wiki filename mapping for cases where the source module name
doesn't directly convert to the wiki filename.

The naive conversion (cloud_google_cloud_registration -> Cloud-Google-Cloud-Registration)
fails for modules where the wiki uses abbreviations, singular forms, or completely
different naming conventions. This mapping provides explicit overrides.

If a module is NOT in this mapping, module_to_wiki_filename() derives the filename
automatically (split on _, capitalize each word, join with -), then falls back to
case-insensitive matching against actual wiki files on disk.
"""

# module_name -> wiki filename stem (without .md)
MODULE_TO_WIKI = {
    "cloud_google_cloud_registration": "Cloud-GCP-Registration",
    "prevention_policies": "Prevention-Policy",
    "sensor_update_policies": "Sensor-Update-Policy",
}

# Modules to skip entirely (no wiki page should be generated or updated)
IGNORED_MODULES = set()
