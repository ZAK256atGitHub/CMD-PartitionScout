"""Release builds of CMD PartitionScout (Spec 038).

``python -m tools.release`` checks the version tag, builds the Linux AppImage,
checks the inventory of shipped components and writes the release notes. The
workflow ``.github/workflows/release.yml`` only calls these commands.
"""
