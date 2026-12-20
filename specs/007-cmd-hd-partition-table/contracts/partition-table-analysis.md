# Analysis Contract: CMD-HD-Partitionstabelle

## Prerequisite

- The existing CMD-HD search result must provide the absolute CMD-HD start position.
- If no CMD-HD position exists, partition table analysis is skipped.

## Table Location

The configuration block is at:

```text
cmd_hd_start_bytes + 0x500
```

The table sector offset is read as big-endian/MSB from:

```text
configuration_block + 0xE6..0xE7
```

The absolute first table sector position is:

```text
cmd_hd_start_bytes + table_sector_offset * 256
```

## Sector Chain

- Read exactly 256 bytes per sector.
- Interpret bytes 0x00-0x01 as the next track/sector link.
- Process eight 32-byte partition entries.
- If next link is `00 FF`, stop normally.
- If the next link is invalid or loops, stop with an error.
- If the next sector exceeds the file, stop with an error.

## Entry Layout

- Byte 0x02: partition type.
- Bytes 0x05-0x14: 16-character partition name.
- Bytes 0x15-0x17: start location in three-byte MSB SCSI blocks.
- Bytes 0x1E-0x1F: size in two-byte MSB SCSI blocks.
- Raw entry: exactly 32 bytes.

## Result Contract

- Valid sectors and entries produce an ordered partition list.
- Invalid entries are omitted individually.
- Global table chain failures produce no successful partial partition list.
- No partition UI or DHD write operation is performed.
