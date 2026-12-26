# ProtonSync runtime

`rclone` is a static Linux x86-64 build of [rclone v1.76.1](https://github.com/rclone/rclone/tree/90b51bb9bccc1df9ab0edb9524b30345315ab00b).
The [entry point](build/main.go) imports only the commands ProtonSync uses.
The registered backends are Proton Drive, local and crypt (a transitive import).
The upstream module defaults to a `-DEV` suffix outside its release pipeline.
The version and module checksums are pinned in [go.mod](build/go.mod) and
[go.sum](build/go.sum). See [notices](NOTICES.txt) for redistribution terms.

## Reproduce the shipped binary

Use Linux x86-64, Go 1.27.5 and Python 3.11 or later. From the repository root run

```sh
runtime/build/verify.sh
```

This downloads the pinned Go modules if absent, builds in a temporary directory
with CGO disabled and paths stripped, then compares the executable and notices
byte for byte. It also checks [SHA256SUMS](SHA256SUMS). No compiler or module
download is needed to use the plugin. A checksum file in the same repository
checks consistency only. Review the source and rebuild from a trusted toolchain
to verify the binary independently.

## Compatibility and updates

The plugin invokes the helper by absolute path. On other Linux architectures
it retains support for a separately installed `/usr/bin/rclone`. The x86-64
build is specific to ProtonSync. Use a full system rclone for unrelated
backends. Both commands use the normal rclone configuration, so keep a backup
before editing shared settings. The helper does not self-update. Update the
plugin to receive runtime changes and refresh any optional service copy as
described in the [update instructions](../README.md#update).
