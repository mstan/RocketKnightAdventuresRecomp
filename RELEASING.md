# Releasing Rocket Knight Adventures

Use the pinned Genesis engine's build and packaging commands. Work from a clean,
committed default-branch checkout with recursive dependencies initialized; merge
shared engine work first and pin its actual default-branch commit. Keep repository
visibility unchanged. Supply an original USA image (1,048,576 bytes, CRC32
`A6EFEC47`) without modifying it; images, extracted assets, saves and settings
are not release inputs.

## Build from source

Use Python 3, Git, CMake 3.24 or newer and Ninja. Windows uses MinGW-w64; Linux
uses GCC or Clang and SDL2 development files.

```sh
python segagenesisrecomp/tools/build_title.py --title . --rom /path/to/rka.bin --build-dir /path/to/build-release --profile release
```

The executable is `bin/RKARecomp.exe` on Windows or `bin/RKARecomp` on Linux.
The title manifest supplies sources, resources and its version. The release
profile enables optimization and disables debug rings; the default quick
profile is for development and is refused by the release packager.

## Package on the target host

Windows:

```sh
python segagenesisrecomp/tools/package_title.py --title title.json --build-dir /path/to/build-release --platform windows --output /path/to/artifacts/RKARecomp-windows-x64-v1.0.4.zip
```

Linux, from the Linux build host:

```sh
python segagenesisrecomp/tools/package_title.py --title title.json --build-dir /path/to/build-release --platform linux --format appimage --output /path/to/artifacts/RKARecomp-linux-x86_64-v1.0.4.AppImage
```

Use the current manifest version in filenames. `--format tar` creates a Linux
archive with a relative launch wrapper. The chosen Linux builder determines
the minimum system-library baseline. AppImages support the FUSE-free
`--appimage-extract-and-run` option.

The engine stages the curated title README, selected cover, launcher assets,
feedback/replay tools, runtime dependency closure, licences and source identities.
Version placeholders are substituted in staged README text. It does not package
leftovers from a reused build folder or modify source during staging.

## Delivery

Review package contents, source identities, checksum and dependency closure.
Keep prior individual gameplay and sound acceptance; packaging does not require
repeating those checks. Publish only from the exact merged default-branch
commit when authorized, and verify uploaded hashes. Preserve user saves/settings
and keep one current archive in each delivery directory.

Renderer development notes remain in `game/CUSTOM-VIDEO.md`; generic release
mechanisms and checks belong in the engine rather than title scripts.
