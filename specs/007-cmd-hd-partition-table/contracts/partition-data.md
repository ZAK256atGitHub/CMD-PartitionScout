# Data Contract: Partitionseintrag

## Stable ID

- A partition ID is created once for each valid entry during table reconstruction.
- It is unique within the runtime partition table result.
- It is independent of table order, name, type, start, size, and UI sorting.
- It remains stable until the partition table is reconstructed for the same open file.

## Partition Fields

- `partition_id`
- `order`
- `partition_number`
- `is_system_partition`
- `partition_type`
- `partition_name`
- `start_scsi_blocks`
- `size_scsi_blocks`
- `raw_data`

## Unit Fields

- `start_scsi_blocks` is 512-byte block count.
- `size_scsi_blocks` is 512-byte block count.
- Table sector locations are 256-byte CMD sector offsets.
- `$E6-$E7` is a CMD sector value, not a SCSI block value.

## System Partition

- Partition 0 is marked as a system partition.
- The system partition uses the documented system type or partition number 0 validation rules.
- No special UI state is added in this feature.

## Raw Data

- `raw_data` is exactly 32 unchanged bytes.
- Raw data remains available even for future file-system or partition-name tooling.
- Invalid entries do not enter the partition list, even if raw bytes are temporarily inspected.
