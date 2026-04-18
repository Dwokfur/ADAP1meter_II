# Changelog

All notable changes to this project will be documented in this file.

##
Saját verzió

- Stabilized Home Assistant device/entity identifiers in `adap1ii` by using config entry based IDs instead of URL-derived IDs.
- Updated device registry identifiers to Home Assistant format: `(DOMAIN, id)`.
- Breaking change: existing entities that were created with older URL-based unique IDs may be recreated after upgrade.
