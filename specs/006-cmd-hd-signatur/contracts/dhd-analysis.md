# Analysis Contract: DHD CMD-HD-Suche

## Signature

Der exakte Bytevektor ist:

```text
43 4D 44 20 48 44 20 20
8D 03 88 8E 02 88 EA 60
```

## Search Sequence

1. Set `X = 0`.
2. Compute candidate signature offset:

```text
candidate_offset = X * 512 + 0x500 + 0xF0
```

`X` counts 512-byte SCSI blocks. The configuration block is LBA `X+2`
(bytes `X*512+0x400` to `X*512+0x5FF`); the signature lies at
`(X*$200+$500)+$F0` per [VICE-Handbuch, Abschnitt 17.12 „The DHD disk image format“](https://vice-emu.sourceforge.io/vice_17.html#SEC440), i.e. `0x5F0` for `X = 0`.

3. If the 16 bytes at `candidate_offset` equal the signature exactly, return `candidate_offset`.
4. Otherwise set `X = X + 128` and repeat.
5. Stop if no complete 16-byte candidate fits in the file.

## I/O Contract

- The file is read only for signature comparison.
- No partition table, volume, or file-system interpretation is performed.
- The file remains owned and locked by the existing project file layer.

## Result Contract

- Success: absolute byte offset and relative file position.
- No signature: offset `None` and no marker.
- Too small or end of file: no marker.
- Read error: no marker and application remains usable.
