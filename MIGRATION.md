From this version, `adap1ii` uses stable config-entry-based IDs for `device_info.identifiers` and entity `unique_id` values.
Existing entities created by older URL-based IDs may appear as new entities after upgrade.
No automatic entity registry migration is included in this release.
After upgrade, review automations/scripts/dashboards and repoint them to the new entity IDs if needed.
You can remove old disabled/orphaned entities from Home Assistant after confirming the new entities are working.
